#!/usr/bin/env python3
"""把人工审批转换为 diff TSV；不调用导入器，不写 registry。"""

import argparse
import csv
from pathlib import Path
import re
import sys


REPO = Path(__file__).resolve().parents[1]
APPROVE = {"approve", "approved", "批准", "是", "y", "yes"}
REJECT = {"reject", "拒绝", "否", "n", "no"}
FIELDS = [
    "term",
    "status",
    "zh",
    "en",
    "target_term",
    "action",
    "source",
    "evidence_url",
    "evidence_quote",
    "source_location",
    "review_number",
    "reason",
]
REQUIRED = {
    "序号",
    "原写法",
    "建议写法",
    "处置建议",
    "审核结论",
    "registry 现状",
    "逐字原文",
    "来源定位",
}
HELP = """采集器实际值域：人工核对；禁止自动入库；模式=<模式>
可带后缀：；同句含术语关键词。模式是采集通道，不是用户指定的处置。
映射表（仅在审核结论明确批准之后）：
parenthetical -> approved，term/en=建议写法，zh=原写法（候选中英配对）
correction -> conflict，term=原写法，action=deprecated（纠正不等于可用别名）
error_expression -> conflict，term=原写法，action=forbidden（目标通常为空）
correction + 已为 alias(deprecated/forbidden) -> conflict，action=recurrence_evidence
已为 preferred / 已为 alias -> 已在库跳过，不生成可导入行
其他模式（包括采集器聚合的逗号组合）或未知处置 -> conflict，并报 stderr
现有导入器不支持给已有概念追加 deprecated/forbidden 或复发证据，
也不读取 action；因此这些行必须隔离为 conflict，不能冒充 alias。
本采集器没有 alias/别名或 new concept/新概念处置字符串，不虚构该值域。
审核：approve/approved/批准/是/y/yes 为批准；reject/拒绝/否/n/no 为否决；
大小写与首尾空格不敏感；空串及其他值均未审核，绝不默认批准。
默认 dry-run：TSV 写 stdout，统计与警告写 stderr，不落盘。
--out 指定计划路径；只有显式 --write 且不带 --dry-run 才写文件，
文件必须位于本仓 artifacts/ 下。导入时仍须另传 --source 与 --evidence-url，
本表 source/evidence_url 列不替代导入器的命令行必填参数。
"""


def convert(data, source, evidence_url):
    """保持输入顺序；映射失败属于批准行子集，不与三种审核状态相加。"""
    output, issues = [], []
    stats = dict.fromkeys(["批准", "否决", "未审核", "映射失败", "已在库跳过"], 0)
    for row in data:
        decision = row.get("审核结论", "").strip().casefold()
        if decision in APPROVE:
            stats["批准"] += 1
        elif decision in REJECT:
            stats["否决"] += 1
            continue
        else:
            stats["未审核"] += 1
            continue
        if row.get("registry 现状", "").strip() in {"已为 preferred", "已为 alias"}:
            stats["已在库跳过"] += 1
            continue
        disposition = row.get("处置建议", "").strip()
        match = re.fullmatch(
            r"人工核对；禁止自动入库；模式=([a-z_,]+)(?:；同句含术语关键词)?",
            disposition,
        )
        mode = match[1] if match else ""
        original, target = (
            row.get("原写法", "").strip(),
            row.get("建议写法", "").strip(),
        )
        result = dict.fromkeys(FIELDS, "")
        result.update(
            term=original,
            status="conflict",
            target_term=target,
            action="unknown",
            source=source,
            evidence_url=evidence_url,
            evidence_quote=row.get("逐字原文", ""),
            source_location=row.get("来源定位", ""),
            review_number=row.get("序号", ""),
        )
        if mode == "parenthetical" and original and target:
            result.update(
                term=target,
                status="approved",
                zh=original,
                en=target,
                action="new_concept",
            )
        elif mode == "correction":
            action = (
                "recurrence_evidence"
                if row.get("registry 现状", "").strip()
                == "已为 alias(deprecated/forbidden)"
                else "deprecated"
            )
            result.update(
                action=action, reason="现有导入器不能安全追加纠正词或复发证据"
            )
        elif mode == "error_expression":
            result.update(action="forbidden", reason="现有导入器不支持 forbidden 处置")
        else:
            result["reason"] = "未知处置、组合模式或缺少术语字段: " + disposition
        if result["status"] == "conflict":
            stats["映射失败"] += 1
            issues.append(
                f"序号 {result['review_number']}: {disposition}: {result['reason']}"
            )
        output.append(result)
    return output, stats, issues


def render(rows):
    # 导入器按物理行和制表符切分，不支持 csv 的跨行引号；转义而非丢掉原文。
    def cell(value):
        return (
            str(value)
            .replace("\\", "\\\\")
            .replace("\t", "\\t")
            .replace("\r", "\\r")
            .replace("\n", "\\n")
        )

    return (
        "\n".join(
            ["\t".join(FIELDS)]
            + ["\t".join(cell(row.get(field, "")) for field in FIELDS) for row in rows]
        )
        + "\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--review", type=Path, required=True, help="人工待审 TSV")
    parser.add_argument("--out", type=Path, help="计划输出的 diff TSV 路径")
    parser.add_argument("--source", required=True, help="来源标识")
    parser.add_argument("--evidence-url", required=True, help="证据 URL 或标识")
    parser.add_argument(
        "--dry-run", action="store_true", help="只输出 stdout；优先于 --write"
    )
    parser.add_argument(
        "--write", action="store_true", help="显式允许写 artifacts/ 下的 --out"
    )
    args = parser.parse_args(argv)
    try:
        with args.review.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if not REQUIRED.issubset(reader.fieldnames or []):
                raise ValueError("待审表缺少必要列")
            data = list(reader)
            if any(
                None in row or any(value is None for value in row.values())
                for row in data
            ):
                raise ValueError("待审表存在列数不匹配的行")
        rows, stats, issues = convert(data, args.source, args.evidence_url)
        text = render(rows)
        if args.write and not args.dry_run:
            if args.out is None:
                raise ValueError("--write 必须同时指定 --out")
            destination = args.out.resolve()
            destination.relative_to(REPO / "artifacts")
            if destination == args.review.resolve():
                raise ValueError("不得覆盖待审表")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        for name, count in stats.items():
            print(f"{name} {count} 条", file=sys.stderr)
        for issue in issues:
            print("映射失败: " + issue, file=sys.stderr)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
