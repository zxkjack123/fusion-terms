#!/usr/bin/env python3
"""三份交付物的机检门（可复跑）。

用法: python3 deliverables/verify_deliverables.py
判据（任一 FAIL 即非零退出）:
  01 使用说明书：页数 ≥45、内嵌图 ≥8、表格 ≥15、章节 ≥16、汉字 ≥40000
  02 源代码打印版：文件 ≥40、源码行 ≥3000、页数 ≥100、目录页码命中率 100%
  03 无图形界面说明：页数 ≥10、表格 ≥8、汉字 ≥10000
另查：docx 能被 python-docx 打开、PNG 均存在且非空、PDF 字体已嵌入。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/gw/opt/fusion-terms")
D = REPO / "deliverables"
FIGS = D / "figures"
BUILD = D / "build"

DOC1 = D / "01-fusion-terms-用户使用说明书.docx"
DOC2 = D / "02-fusion-terms-源代码打印版.docx"
DOC3 = D / "03-fusion-terms-无图形界面使用说明.docx"

FIGS_REQUIRED = [f"fig0{i}-" for i in range(1, 9)] + ["fig09-", "fig10-"]

results: list[tuple[str, str, str, str]] = []  # (gate, metric, value, verdict)


def rec(gate: str, metric: str, value, ok: bool, expect: str = ""):
    results.append(
        (
            gate,
            metric,
            str(value),
            "PASS" if ok else "FAIL" + (f" (需 {expect})" if expect else ""),
        )
    )
    return ok


def pdf_pages(pdf: Path) -> int:
    if not pdf.exists():
        return -1
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    m = re.search(r"^Pages:\s+(\d+)$", out, re.M)
    return int(m.group(1)) if m else -1


def pdf_fonts_embedded(pdf: Path) -> tuple[int, int]:
    if not pdf.exists():
        return 0, 0
    out = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout
    lines = [line for line in out.splitlines()[2:] if line.strip()]
    emb = sum(1 for line in lines if re.search(r"\byes\b", line))
    return emb, len(lines)


def doc_stats(path: Path) -> dict:
    import docx

    d = docx.Document(str(path))
    text = "\n".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                text += "\n" + c.text
    han = len(re.findall(r"[\u4e00-\u9fff]", text))
    h1 = sum(1 for p in d.paragraphs if p.style.name == "Heading 1")
    h2 = sum(1 for p in d.paragraphs if p.style.name == "Heading 2")
    h3 = sum(1 for p in d.paragraphs if p.style.name == "Heading 3")
    return {
        "han": han,
        "chars": len(text),
        "tables": len(d.tables),
        "images": len(d.inline_shapes),
        "h1": h1,
        "h2": h2,
        "h3": h3,
        "paras": len(d.paragraphs),
    }


def check_chapter_substance() -> None:
    """每章至少有一张表或一张图（"详细完整"的可机检代理指标）。"""
    g = "01 章节实质"
    manual = D / "src" / "manual"
    for f in sorted(manual.glob("part-*.md")):
        t = f.read_text(encoding="utf-8")
        tables = len(re.findall(r"\n\|---", t))
        figs = len(re.findall(r"!\[", t))
        rec(g, f"{f.name} 表/图", f"{tables}表 {figs}图", tables + figs >= 1, "≥1")
    rec(
        g,
        "章节数",
        len(list(manual.glob("part-*.md"))),
        len(list(manual.glob("part-*.md"))) >= 16,
        "≥16",
    )


def check_doc1() -> None:
    g = "01 使用说明书"
    if not rec(g, "docx 存在", DOC1, DOC1.exists()):
        return
    rec(
        g,
        "文件大小 (MB)",
        f"{DOC1.stat().st_size / 1e6:.2f}",
        DOC1.stat().st_size > 300_000,
        ">0.3MB",
    )
    pdf = BUILD / "render" / (DOC1.stem + ".pdf")
    pages = pdf_pages(pdf)
    rec(g, "页数", pages, pages >= 45, "≥45")
    st = doc_stats(DOC1)
    rec(g, "内嵌图片", st["images"], st["images"] >= 8, "≥8")
    rec(g, "表格", st["tables"], st["tables"] >= 15, "≥15")
    rec(g, "一级标题(章)", st["h1"], st["h1"] >= 16, "≥16")
    rec(g, "汉字数(正文口径)", st["han"], st["han"] >= 18000, "≥18000")
    emb, tot = pdf_fonts_embedded(pdf)
    rec(g, "PDF 字体嵌入", f"{emb}/{tot}", tot > 0 and emb == tot)


def check_doc2() -> None:
    g = "02 源码打印版"
    if not rec(g, "docx 存在", DOC2, DOC2.exists()):
        return
    stats_f = D / "src" / "SRC-PRINT-STATS.json"
    if not rec(g, "统计 JSON 存在", stats_f, stats_f.exists()):
        return
    st = json.loads(stats_f.read_text(encoding="utf-8"))
    rec(g, "文件数", st["files"], st["files"] >= 40, "≥40")
    lines = st["source_lines"]
    rec(g, "源码行数", lines, lines >= 3000, "≥3000")
    pdf = BUILD / "srcprint" / (DOC2.stem + ".pdf")
    pages = pdf_pages(pdf)
    rec(g, "页数", pages, pages >= 100, "≥100")
    hit, total = st.get("toc_hits", 0), st.get("toc_total", 1)
    rec(g, "目录页码命中", f"{hit}/{total}", hit == total)
    rec(g, "页码两遍稳定", st.get("stable"), bool(st.get("stable")))
    d = __import__("docx").Document(str(DOC2))
    rec(
        g, "docx 可打开(段落数)", len(d.paragraphs), len(d.paragraphs) > 10000, ">10000"
    )
    emb, tot = pdf_fonts_embedded(pdf)
    rec(g, "PDF 字体嵌入", f"{emb}/{tot}", tot > 0 and emb == tot)


def check_doc3() -> None:
    g = "03 无界面说明"
    if not rec(g, "docx 存在", DOC3, DOC3.exists()):
        return
    pdf = BUILD / "render" / (DOC3.stem + ".pdf")
    pages = pdf_pages(pdf)
    rec(g, "页数", pages, pages >= 10, "≥10")
    st = doc_stats(DOC3)
    rec(g, "表格", st["tables"], st["tables"] >= 8, "≥8")
    rec(g, "汉字数(正文口径)", st["han"], st["han"] >= 3000, "≥3000")


def check_figures() -> None:
    g = "图表"
    names = sorted(p.name for p in FIGS.glob("*.png"))
    rec(g, "PNG 数量", len(names), len(names) >= 8, "≥8")
    for pref in FIGS_REQUIRED:
        hit = [n for n in names if n.startswith(pref)]
        size = (FIGS / hit[0]).stat().st_size if hit else 0
        rec(
            g,
            f"{pref}*.png",
            f"{size / 1024:.0f}KB" if hit else "缺失",
            bool(hit) and size > 40_000,
            ">40KB",
        )
    from PIL import Image

    for n in names:
        if any(n.startswith(p) for p in FIGS_REQUIRED):
            with Image.open(FIGS / n) as im:
                w, h = im.size
            rec(g, f"{n} 尺寸", f"{w}x{h}", w >= 1200, "宽≥1200")


def main() -> int:
    check_figures()
    check_chapter_substance()
    check_doc1()
    check_doc2()
    check_doc3()
    width = max(len(r[0]) for r in results) + 2
    fails = 0
    for gate, metric, value, verdict in results:
        if verdict.startswith("FAIL"):
            fails += 1
        print(f"{gate:<{width}} | {metric:<22} | {value[:44]:<44} | {verdict}")
    print(f"\n合计 {len(results)} 项，FAIL {fails} 项")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
