#!/usr/bin/env python3
"""只读采集术语候选；人工审核之前绝不入库。仅依赖标准库和 zstd CLI。"""

import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

KW = [
    "术语",
    "译名",
    "误译",
    "错译",
    "改名",
    "更正",
    "纠正",
    "应改为",
    "应为",
    "建议改为",
    "统一为",
    "统一术语",
    "用词",
    "写法",
    "缩写",
    "全称",
    "译法",
    "不叫",
    "不能译",
    "宜称",
    "改称",
    "规范名称",
    "标准译名",
    "中译",
    "翻译成",
    "译作",
    "译成",
    "应该叫",
    "别叫",
    "别用",
    "不该用",
    "写错",
    "写反",
    "概念错",
    "定义错",
    "terminology",
    "mistranslat",
    "should be called",
    "should read",
    "rename",
    "glossary",
    "typo",
    "does not mean",
    "acronym",
    "translation of",
    "wrong term",
]
KW_RE = re.compile("|".join(map(re.escape, KW)), re.I)
PAIR_RE = re.compile(
    r"([^\n。！？；;，,]{1,200}?)\s*(?:应改为|更正为|应为|宜作|不该用|别用|改成|规范的写法是)\s*([^\n。！？；;，,]+)"
)
BAD_RE = re.compile(r"([^\n。！？；;，,]{1,200}?)是错误表达")
PAREN_RE = re.compile(
    r"([\u4e00-\u9fff][\u4e00-\u9fff\s·-]{0,199})[（(]([A-Za-z][A-Za-z0-9\s/-]*)[）)]"
)
FIELDS = [
    "序号",
    "原写法",
    "建议写法",
    "处置建议",
    "来源类型",
    "来源定位",
    "逐字原文",
    "出现次数",
    "registry 现状",
    "审核结论",
]
REPO = Path(__file__).resolve().parents[1]


def blocks_to_text(content):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(
        b.get("text") or ""
        for b in content
        if isinstance(b, dict) and b.get("type") == "text"
    )


def parse_json_lines(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def human_records(events, workspace, sid, context=3):
    messages = [
        e for e in events if e.get("type") in ("user/message", "assistant/message")
    ]

    def human(e):
        return (
            e.get("type") == "user/message"
            and (e.get("data", {}).get("source") or {}).get("kind") == "user"
        )

    result = []
    for i, e in enumerate(messages):
        if human(e):
            result.append(
                {
                    "text": blocks_to_text(e.get("data", {}).get("content")),
                    "location": f"{sid[:8]}:{e.get('seq')}",
                    "workspace": workspace,
                    "full_session_id": sid,
                    "context": [
                        {
                            "seq": m.get("seq"),
                            "text": blocks_to_text(m.get("data", {}).get("content")),
                        }
                        for m in messages[max(0, i - context) : i + context + 1]
                        if not human(m)
                    ],
                }
            )
    return result


STOP_WORDS = {
    "不要",
    "不能",
    "需要",
    "应该",
    "可以",
    "必须",
    "建议",
    "请",
    "这个",
    "那个",
}
FORBIDDEN = set('`=(){}[]<>#$;"\\/')

# 领域闸采用“聚变领域正向锚 + 非领域工作流负向锚 + registry 已知词形”三路判定。
# 正向锚优先于负向锚，避免诸如“聚变工作流”之类含通用流程词的真实领域语句被误杀。
DOMAIN_KEYWORDS = (
    "聚变",
    "托卡马克",
    "仿星器",
    "等离子体",
    "偏滤器",
    "包层",
    "第一壁",
    "中子",
    "氚",
    "氘",
    "磁约束",
    "惯性约束",
    "磁场",
    "极向",
    "环向",
    "磁通",
    "磁链",
    "磁面",
    "输运",
    "湍流",
    "约束时间",
    "加热",
    "电流驱动",
    "中性束",
    "回旋",
    "电子回旋",
    "离子回旋",
    "射频",
    "燃料循环",
    "除氚",
    "渗透器",
    "真空室",
    "低场侧",
    "高场侧",
    "停机剂量",
    "活化",
    "辐射",
    "轫致辐射",
    "汤姆逊散射",
    "粒子通量",
    "热流",
    "热负荷",
    "面向等离子体",
    "plasma",
    "fusion",
    "tokamak",
    "stellarator",
    "divertor",
    "blanket",
    "first wall",
    "neutron",
    "tritium",
    "deuterium",
    "magnetic confinement",
    "inertial confinement",
    "poloidal",
    "toroidal",
    "magnetic flux",
    "transport",
    "turbulence",
    "confinement",
    "neutral beam",
    "cyclotron",
    "fuel cycle",
    "detritiation",
    "vacuum vessel",
)
NON_DOMAIN_WORKFLOW_KEYWORDS = (
    "回父级",
    "父级",
    "协调者",
    "规程层",
    "修订模式",
    "子代理",
    "代理",
    "handoff",
    "orchestrator",
    "preset",
    "工作流",
    "会话",
    "任务卡",
    "看板",
    "工具仓",
    "agent",
    "prompt",
    "system message",
)


def valid_term(term):
    return (
        2 <= len(term) <= 30
        and not any(c in FORBIDDEN for c in term)
        and term not in STOP_WORDS
        and bool(re.search(r"[\u4e00-\u9fff]|[A-Za-z]{2,}", term))
    )


def valid_left(term):
    return (
        len(term) <= 15
        and all(c.isalpha() for c in term)
        and term[0] not in "的了是在和与或等这那"
        and term[-1] not in "的了是在和与或等这那"
    )


def extract_signals(text, location, workspace="", source_type="会话"):
    rows = []

    def add(pattern, wrong, right, sentence):
        wrong, right = wrong.strip(" \t“”‘’"), right.strip(" \t“”‘’")
        if not valid_term(wrong) or (right and not valid_term(right)):
            return
        if pattern in ("correction", "parenthetical") and not valid_left(wrong):
            return
        if pattern == "parenthetical" and not (
            re.fullmatch(r"[A-Za-z ]+", right) and sum(c.isalpha() for c in right) >= 3
        ):
            return
        quote = (
            sentence if len(sentence) <= 400 else sentence[:199] + "…" + sentence[-200:]
        )
        rows.append(
            {
                "pattern": pattern,
                "wrong": wrong,
                "right": right,
                "text": quote,
                "term_context": bool(KW_RE.search(sentence)),
                "location": location,
                "workspace": workspace,
                "source_type": source_type,
            }
        )

    for sentence in re.findall(r"[^。！？\n]+[。！？]?|\n", text):
        for m in PAIR_RE.finditer(sentence):
            add("correction", m[1], m[2], sentence)
        for m in BAD_RE.finditer(sentence):
            add("error_expression", m[1], "", sentence)
        if False:  # keyword 仅作同句上下文标记，不独立产生候选
            add("keyword", sentence.rstrip("。！？"), "", sentence)
        for m in PAREN_RE.finditer(sentence):
            add("parenthetical", m[1], m[2], sentence)
    return rows


def bounded_files(root, maxdepth, maxfiles, stats):
    """深度为根目录以下层数。文件预算计所有文件，不仅 Office 后缀。"""
    root = Path(root).expanduser()
    if str(root.resolve()).startswith("/mnt/nas"):
        raise ValueError("禁止递归 NAS 根目录")
    if not root.is_dir():
        raise FileNotFoundError(root)
    count = 0

    def onerror(error):
        raise error

    for current, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        depth = len(Path(current).relative_to(root).parts)
        dirs[:] = sorted(d for d in dirs if not (Path(current) / d).is_symlink())
        if depth >= maxdepth:
            stats["depth_pruned_directories"] += len(dirs)
            dirs[:] = []
        for name in sorted(files):
            if count >= maxfiles:
                stats["file_limit_reached"] += 1
                return
            count += 1
            stats["files_enumerated"] += 1
            p = Path(current) / name
            if not p.is_symlink():
                yield p


def office_parts(path):
    """返回 (部件路径, 节点标识, 类型, 文本)，不采正文。"""
    items = []
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            name = info.filename
            comments = (
                re.fullmatch(r"word/comments[^/]*\.xml", name)
                or re.fullmatch(r"ppt/(?:comments|threadedComments)/[^/]+\.xml", name)
                or re.fullmatch(r"xl/comments[^/]*\.xml", name)
                or re.fullmatch(r"xl/threadedComments/[^/]+\.xml", name)
            )
            revisions = (
                path.suffix.lower() == ".docx"
                and name.startswith("word/")
                and name.endswith(".xml")
                and not comments
            )
            if not comments and not revisions:
                continue
            if info.file_size > 32 * 1024 * 1024:
                raise ValueError(f"XML 部件超过 32 MiB: {name}")
            xml = ET.fromstring(z.read(info))
            for index, node in enumerate(xml.iter()):
                tag = node.tag.rsplit("}", 1)[-1]
                is_revision = revisions and node.tag in (
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}ins",
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}del",
                )
                is_comment = comments and tag in ("comment", "cm", "threadedComment")
                if not is_revision and not is_comment:
                    continue
                parts = []
                for leaf in node.iter():
                    local = leaf.tag.rsplit("}", 1)[-1]
                    if local in ("t", "delText", "text") and leaf.text:
                        parts.append(leaf.text)
                    elif local in ("br", "cr"):
                        parts.append("\n")
                    elif local == "tab":
                        parts.append("\t")
                text = "".join(parts)
                if text:
                    identifier = next(
                        (
                            v
                            for k, v in node.attrib.items()
                            if k.rsplit("}", 1)[-1] in ("id", "idx", "ref")
                        ),
                        str(index),
                    )
                    items.append((name, identifier, tag, text))
    return items


def extract_office_texts(path):
    return [item[3] for item in office_parts(path)]


def load_registry(repo):
    result = {}
    for name, fields in [
        ("aliases.tsv", ("alias",)),
        ("concepts.tsv", ("preferred_zh", "preferred_en")),
    ]:
        path = Path(repo) / "terms" / "registry" / name
        with path.open(encoding="utf-8-sig") as f:
            lines = iter(f)
            header = next(lines, "").lstrip("# ").rstrip("\n")
            reader = csv.DictReader(
                (line for line in lines if not line.startswith("#")),
                fieldnames=header.split("\t"),
                delimiter="\t",
            )
            if not reader.fieldnames or not all(
                field in reader.fieldnames for field in fields
            ):
                raise ValueError(f"registry 表头错误: {path}")
            for row in reader:
                for field in fields:
                    value = row.get(field, "").strip()
                    if value:
                        result.setdefault(value.casefold(), []).append(
                            {
                                "concept_id": row.get("concept_id", ""),
                                "kind": row.get("kind", "preferred"),
                                "scope": row.get("scope", ""),
                            }
                        )
    return result


def registry_status(wrong, right, repo=REPO, index=None):
    """Return the strongest existing-registry coverage for a candidate pair.

    Both the wrong form and the suggested right form are queried (trimmed,
    case-insensitive, exact-form).  Preferred wins over accepted alias, which
    wins over deprecated/forbidden; an accepted alias must not be reported as
    deprecated just because it shares the legacy label bucket.
    """
    index = load_registry(repo) if index is None else index
    hits = []
    for value in (wrong, right):
        key = (value or "").strip().casefold()
        if key:
            hits.extend(index.get(key, []))
    if any(hit.get("kind") == "preferred" for hit in hits):
        return "已为 preferred"
    if any(hit.get("kind") == "alias" for hit in hits):
        return "已为 alias"
    return "已为 alias(deprecated/forbidden)" if hits else "未收录"


def domain_relevant(row, index=None):
    """确定性领域闸：聚变/registry 正锚优先；明确工作流负锚过滤；其余默认过滤。"""
    index = {} if index is None else index
    wrong = (row.get("wrong") or "").strip()
    right = (row.get("right") or "").strip()
    text = (row.get("text") or "").strip()
    combined = " ".join((wrong, right, text)).casefold()
    if any(term.casefold() in combined for term in DOMAIN_KEYWORDS):
        return True
    if wrong.casefold() in index or (right and right.casefold() in index):
        return True
    if any(term.casefold() in combined for term in NON_DOMAIN_WORKFLOW_KEYWORDS):
        return False
    return False


def filter_domain_rows(rows, index=None, enabled=True):
    """返回待审领域候选与可审计统计；原始 rows 不做原地修改。"""
    if not enabled:
        return list(rows), {
            "domain_filter_enabled": False,
            "domain_filtered_rows": 0,
            "domain_kept_rows": len(rows),
        }
    kept = [row for row in rows if domain_relevant(row, index=index)]
    return kept, {
        "domain_filter_enabled": True,
        "domain_filtered_rows": len(rows) - len(kept),
        "domain_kept_rows": len(kept),
    }


def aggregate(rows, index):
    grouped = {}
    for row in rows:
        key = (row["wrong"], row["right"])
        grouped.setdefault(key, []).append(row)
    output = []
    for number, (key, items) in enumerate(grouped.items(), 1):
        wrong, right = key
        pattern = ",".join(sorted({r["pattern"] for r in items}))
        # 只合并重复位置；引文与定位一一对应，以 JSON 数组保留全部原文。
        unique = list(
            {
                (r["source_type"], r["workspace"], r["location"], r["text"]): r
                for r in items
            }.values()
        )
        output.append(
            dict(
                zip(
                    FIELDS,
                    [
                        number,
                        wrong,
                        right,
                        "人工核对；禁止自动入库；模式="
                        + pattern
                        + (
                            "；同句含术语关键词"
                            if any(r.get("term_context") for r in items)
                            else ""
                        ),
                        " / ".join(sorted({r["source_type"] for r in unique})),
                        json.dumps(
                            [
                                {"证据": r["location"], "工作区": r["workspace"]}
                                for r in unique[:3]
                            ],
                            ensure_ascii=False,
                        ),
                        json.dumps([unique[0]["text"]], ensure_ascii=False),
                        len(unique),
                        registry_status(wrong, right, index=index),
                        "",
                    ],
                    strict=False,
                )
            )
        )
    return output


def selftest():
    checks = []
    for operator in ["改成", "应改为", "应为", "更正为", "宜作"]:
        checks.append(
            (
                operator,
                any(
                    r["wrong"] == "旧词" and r["right"] == "新词"
                    for r in extract_signals("旧词" + operator + "新词", "s:1")
                ),
            )
        )
    checks.extend(
        [
            (
                "错误表达",
                any(
                    r["pattern"] == "error_expression"
                    for r in extract_signals("旧词是错误表达", "s:1")
                ),
            ),
            ("关键词不独立出候选", extract_signals("译名有误", "s:1") == []),
            (
                "括号对",
                any(
                    r["right"] == "neutron"
                    for r in extract_signals("中子（neutron）", "s:1")
                ),
            ),
            (
                "排除代理",
                human_records(
                    [
                        {
                            "type": "user/message",
                            "data": {
                                "source": {"kind": "agent-inbox"},
                                "content": "甲改为乙",
                            },
                        }
                    ],
                    "ws",
                    "sid",
                )
                == [],
            ),
            (
                "审核为空",
                aggregate(extract_signals("旧词改成新词", "s:1"), {})[0]["审核结论"]
                == "",
            ),
        ]
    )
    for name, ok in checks:
        print(f"{name}: {'PASS' if ok else 'FAIL'}")
    return 0 if all(ok for _, ok in checks) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since-days", type=float, default=14)
    parser.add_argument("--office-root", action="append")
    parser.add_argument(
        "--session-root", type=Path, default=Path.home() / ".dsh/sessions"
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO / "artifacts/terminology_signals" / dt.date.today().isoformat(),
    )
    parser.add_argument("--maxdepth", type=int, default=4)
    parser.add_argument(
        "--max-files", type=int, default=50000, help="每个办公根目录的所有文件枚举上限"
    )
    parser.add_argument("--max-session-files", type=int, default=20000)
    parser.add_argument("--max-messages", type=int, default=20000)
    parser.add_argument("--max-docs", type=int, default=3000)
    parser.add_argument("--top", type=int, default=200)
    parser.add_argument("--max-rows", type=int, default=50000)
    parser.add_argument(
        "--no-domain-filter", action="store_true", help="显式关闭聚变领域过滤；默认开启"
    )
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if (
        args.since_days < 0
        or args.maxdepth < 0
        or min(
            args.max_files,
            args.max_session_files,
            args.max_messages,
            args.max_docs,
            args.top,
            args.max_rows,
        )
        < 1
    ):
        parser.error("窗口/深度不得为负，上限必须为正")
    out = args.out.expanduser().resolve()
    for root in [args.session_root, *(args.office_root or ["/home/gw/work"])]:
        if not Path(root).expanduser().is_dir():
            parser.error(f"根目录不存在: {root}")
    registry = (REPO / "terms/registry").resolve()
    if out == registry or registry in out.parents:
        parser.error("输出目录不得位于 registry")
    for name in [
        "术语候选待审.tsv",
        "候选明细全量.tsv",
        "采集统计.json",
        "采集说明.md",
    ]:
        target = out / name
        if target.is_symlink():
            parser.error("输出文件不得是符号链接")
    now = dt.datetime.now().astimezone()
    cutoff = now.timestamp() - args.since_days * 86400
    stats = Counter(
        {
            k: 0
            for k in [
                "session_files",
                "office_documents",
                "session_files_read",
                "office_documents_read",
                "human_messages",
                "candidate_count",
                "depth_pruned_directories",
                "files_enumerated",
                "file_limit_reached",
            ]
        }
    )
    rows, errors = [], []
    truncated = []
    hits = Counter(
        {k: 0 for k in ["correction", "error_expression", "keyword", "parenthetical"]}
    )
    parts_seen = Counter()
    index = load_registry(REPO)

    def consume(text, location, workspace, source_type):
        signals = extract_signals(text, location, workspace, source_type)
        remaining = max(0, args.max_rows - len(rows))
        if len(signals) > remaining and "max_rows" not in truncated:
            truncated.append("max_rows")
        rows.extend(signals[:remaining])
        hits.update(r["pattern"] for r in signals)
        return bool(signals)

    try:
        for p in bounded_files(args.session_root, 2, args.max_session_files, stats):
            if p.name != "session.v4.jsonl.zstd" or p.stat().st_mtime < cutoff:
                continue
            stats["session_files"] += 1
            try:
                proc = subprocess.run(
                    ["zstd", "-dc", str(p)],
                    capture_output=True,
                    timeout=300,
                    check=True,
                )
                events = parse_json_lines(proc.stdout.decode("utf-8"))
                stats["session_files_read"] += 1
                ws = str(p.parent.parent.relative_to(args.session_root.expanduser()))
                for record in human_records(events, ws, p.parent.name):
                    if stats["human_messages"] >= args.max_messages:
                        truncated.append("max_messages")
                        break
                    stats["human_messages"] += 1
                    consume(record["text"], record["location"], ws, "会话")
                if "max_messages" in truncated:
                    break
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                errors.append({"path": str(p), "error": str(exc)})
    except (OSError, ValueError) as exc:
        errors.append({"path": str(args.session_root), "error": str(exc)})
    seen = set()
    for root in args.office_root or ["/home/gw/work"]:
        try:
            for p in bounded_files(root, args.maxdepth, args.max_files, stats):
                if (
                    p.suffix.lower() not in (".docx", ".pptx", ".xlsx")
                    or p.name.startswith("~$")
                    or p.stat().st_mtime < cutoff
                ):
                    continue
                if p.resolve() in seen:
                    continue
                if stats["office_documents"] >= args.max_docs:
                    if "max_docs" not in truncated:
                        truncated.append("max_docs")
                    break
                seen.add(p.resolve())
                stats["office_documents"] += 1
                try:
                    for part, identifier, kind, text in office_parts(p):
                        parts_seen[part] += 1
                        consume(
                            text,
                            f"{p.resolve()}!{part}#{kind}:{identifier}",
                            str(Path(root).expanduser()),
                            "办公修订批注",
                        )
                    stats["office_documents_read"] += 1
                except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
                    errors.append({"path": str(p), "error": str(exc)})
        except (OSError, ValueError) as exc:
            errors.append({"path": str(root), "error": str(exc)})
    if stats["file_limit_reached"]:
        truncated.append("max_files")
    review_rows, domain_stats = filter_domain_rows(
        rows, index=index, enabled=not args.no_domain_filter
    )
    candidates = aggregate(review_rows, index)
    stats["candidate_count"] = len(candidates)
    stats["raw_hits"] = len(rows)
    stats["distinct_pairs"] = len(candidates)
    for key, value in domain_stats.items():
        stats[key] = value
    registry_counts = dict(Counter(r["registry 现状"] for r in candidates))
    candidates.sort(key=lambda r: (r["registry 现状"] != "未收录", -r["出现次数"]))
    candidates = candidates[: args.top]
    stats["review_rows"] = len(candidates)
    summary = dict(
        stats,
        degraded=bool(errors),
        degraded_count=len(errors),
        degraded_files=[e["path"] for e in errors[:20]],
        registry_counts=registry_counts,
        truncated=bool(truncated),
        truncated_reason=truncated,
        pattern_hits=dict(hits),
        errors=errors,
        office_parts=dict(parts_seen),
        window={
            "since": dt.datetime.fromtimestamp(cutoff, now.tzinfo).isoformat(),
            "until": now.isoformat(),
            "basis": "文件 mtime；入选会话读取全部真人消息",
        },
        roots={
            "sessions": str(args.session_root),
            "office": args.office_root or ["/home/gw/work"],
        },
        limits={
            "office_maxdepth": args.maxdepth,
            "max_files_per_office_root": args.max_files,
            "max_session_files": args.max_session_files,
            "max_messages": args.max_messages,
            "max_docs": args.max_docs,
        },
        samples=rows[:50],
    )
    out.mkdir(parents=True, exist_ok=True)
    with (out / "术语候选待审.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        writer.writerows(candidates)
    with (out / "候选明细全量.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        for number, row in enumerate(rows, 1):
            detail = aggregate([row], index)[0]
            detail["序号"] = number
            writer.writerow(detail)
    summary["errors"] = errors[:20]
    serialized = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if len(serialized.encode("utf-8")) > 2 * 1024 * 1024:
        summary["samples"] = []
        summary["office_parts"] = {}
        serialized = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    (out / "采集统计.json").write_text(serialized, encoding="utf-8")
    warning = (
        "本次为部分结果，因上限截断，未覆盖: " + ", ".join(truncated)
        if truncated
        else "本次未触发文件/消息/文档上限。"
    )
    explanation = f"""# 术语信号采集说明

**{warning}** 明细行上限: {args.max_rows}；若超过上限，明细表按扫描顺序截断并在统计中标记 `max_rows`。

窗口: {summary["window"]["since"]} 至 {now.isoformat()}，按文件 mtime 筛选，不按消息日期筛选。
会话根: {args.session_root}。办公根: {summary["roots"]["office"]}。
深度上限: {args.maxdepth}；每办公根文件枚举上限: {args.max_files}。
会话文件 {stats["session_files"]}，办公文档 {stats["office_documents"]}，真人消息 {stats["human_messages"]}。
原始命中 {stats["raw_hits"]}，聚合后对数 {stats["distinct_pairs"]}，待审表 {stats["review_rows"]}（top={args.top}）。
聚合后 registry 分布: {registry_counts}。领域过滤默认开启={domain_stats["domain_filter_enabled"]}；过滤原始候选 {domain_stats["domain_filtered_rows"]} 行，保留 {domain_stats["domain_kept_rows"]} 行；可用 `--no-domain-filter` 显式关闭。
坏会话 {sum(e["path"].endswith(".zstd") for e in errors)}，打不开的 Office {sum(not e["path"].endswith(".zstd") for e in errors)}；以解压/JSON/XML/ZIP 解析异常判定，计入扫描文件分母但不计成功消息。统计 JSON 仅保留聚合数字、至多50条样例和20条错误路径；完整逐条证据只在明细 TSV。
消息/文档截断: {truncated}。消息上限 {args.max_messages}，文档上限 {args.max_docs}。
扫描错误 {len(errors)}，文件上限触发 {stats["file_limit_reached"]}，深度剪枝目录 {stats["depth_pruned_directories"]}。具体错误见采集统计。

只采真人 source.kind=user 的 user/message，以及 Office 修订与批注。统计 JSON 不保留会话上下文全文。
逐字原文为命中所在句，按。！？及换行切句，保持句内原字；超400字符保留前199和后200字符并插入…，含省略号总长400。TSV 使用 JSON 数组编码。待审表按原写法与建议写法聚合，保留扫描顺序首次句级证据与最多三个来源。扫描顺序按路径排序，不声称是事件时间最早。裸箭头及裸写成不作为纠正符；候选限定2至30字符并排除代码字符和功能停用词。
registry 现状为大小写不敏感（去首尾空白）的精确词形查询，同时查询原写法与非空建议写法；任一侧命中 preferred 返回“已为 preferred”，否则命中可接受 alias 返回“已为 alias”，仅命中 deprecated/forbidden 返回“已为 alias(deprecated/forbidden)”，否则“未收录”。它不证明概念语义已覆盖，也不自动批准条目；冲突和政策变化仍需人工检查。
领域闸只影响待审表，不删除“候选明细全量.tsv”中的原始命中。判定顺序为：句内/词形命中聚变领域关键词或 registry 已知精确词形时优先放行；随后拦截父级/协调者/规程层/修订模式/agent 等明确工作流负向词；其余候选默认过滤。正向领域锚优先于负向工作流锚，尽量避免真实聚变语境被误杀；未知新术语若上下文缺少任一领域锚，可能被过滤，这是确定性白名单策略的已知代价。
所有审核结论为空，只有人工批准才能进入后续入库流程。本脚本没有 registry 写入功能。

未覆盖: NAS 文档未扫；根目录外、超深度、超文件上限的文件未扫；符号链接未跟随；图片未 OCR；PDF 未扫；Office 正文未扫；已接受且消失的修订未扫；不支持加密 Office；异常文件未计为成功解析。
Office 作者身份未鉴别，所选根下其他作者批注也可能出现，需人工确认是否本人修订。旧文件被复制后 mtime 变化可能进入窗口。
公司名、符号是否真是术语不做判断，只做模式抽取，这类判断归人和后续审阅。本工具目前只能做线索收集，不能做候选推荐。keyword 不独立生成候选，只为同句已有命中标记术语上下文。纠正对和括号对的左侧最多15字、仅字母或汉字、首尾排除的了是在和与或等这那；括号右侧仅英文字母及空格、至少3字母。这些机械形态闸不是名词或术语的语义判断，且会漏掉等离子体等合法术语。
定时调用退出码：0 表示成功写出可用结果（坏文件标记 degraded，上限截断标记 truncated）；1 表示成功读取的会话与文档文件数均为零；2 表示输入错误。坏文件数量 {len(errors)}，成功读取会话 {stats["session_files_read"]}、文档 {stats["office_documents_read"]}。
"""
    (out / "采集说明.md").write_text(explanation, encoding="utf-8")
    print(
        json.dumps(
            {
                k: v
                for k, v in summary.items()
                if k not in ("session_contexts", "office_parts")
            },
            ensure_ascii=False,
        )
    )
    return 1 if stats["session_files_read"] + stats["office_documents_read"] == 0 else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        print(f"输入或输出错误: {exc}", file=sys.stderr)
        sys.exit(2)
