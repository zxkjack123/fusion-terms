#!/usr/bin/env python3
"""fusion-terms 源代码打印版 docx 生成器（两遍法：目录页码取自真实渲染）

用法:
  python3 deliverables/build_src_print.py --out deliverables/02-...docx \
      --title "fusion-terms 源代码打印版" --version v2026.11.08

版式: A4 / 页边距 1.8cm(上下) 2.0cm(左右) / Consolas 7.5pt / 每文件独立起页 /
      行号右对齐 / 行号与正文间两空格 / 页眉文档名 / 页脚「第 X 页 / 共 Y 页」/
      目录表含真实起始页（渲染后回填并复核未漂移）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/gw/opt/fusion-terms")
BUILD = REPO / "deliverables" / "build"
FONT_MONO = "Consolas"

INCLUDE_GLOBS = [
    ("pipeline", "*.py"),
    ("scripts", "*.py"),
    ("tests", "*.py"),
]
EXTRA_FILES = [
    "config.toml",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    ".pre-commit-config.yaml",
]
EXCLUDE_DIR_PARTS = {
    "__pycache__",
    ".venv",
    ".git",
    "artifacts",
    "dist",
    "build",
    ".dsh",
    "deliverables",
}
MAX_COLS = 108


def gather() -> list[Path]:
    files: list[Path] = []
    for sub, pat in INCLUDE_GLOBS:
        d = REPO / sub
        if not d.is_dir():
            continue
        for p in sorted(d.glob(pat)):
            if any(part in EXCLUDE_DIR_PARTS for part in p.parts):
                continue
            files.append(p)
    for f in EXTRA_FILES:
        p = REPO / f
        if p.exists():
            files.append(p)
    return files


def sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def expand(path: Path) -> tuple[list[str], int]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines, len(lines)


def wrap(line: str) -> list[str]:
    line = line.expandtabs(4).rstrip("\n")
    if len(line) <= MAX_COLS:
        return [line]
    out, cur = [], line
    while len(cur) > MAX_COLS:
        out.append(cur[:MAX_COLS] + " \\")
        cur = "    " + cur[MAX_COLS:]
    out.append(cur)
    return out


def build_docx(
    files: list[Path], out: Path, title: str, version: str, pages: dict[str, str] | None
) -> dict:
    import docx
    from docx.shared import Cm, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    d = docx.Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = Cm(1.8)
    sec.bottom_margin = Cm(1.8)
    sec.left_margin = Cm(2.0)
    sec.right_margin = Cm(2.0)
    sec.header_distance = Cm(1.0)
    sec.footer_distance = Cm(1.0)

    style = d.styles["Normal"]
    style.font.name = FONT_MONO
    style.font.size = Pt(7.5)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rf)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(k), FONT_MONO)
    pf = style.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = Pt(9)
    pf.first_line_indent = Pt(0)

    def para(
        text="",
        size=7.5,
        bold=False,
        font=FONT_MONO,
        space_before=0,
        space_after=0,
        line_spacing=None,
        align=None,
        page_break=False,
    ):
        p = d.add_paragraph()
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = Pt(line_spacing) if line_spacing else 1.0
        if align is not None:
            p.alignment = align
        if page_break:
            p.paragraph_format.page_break_before = True
        if text:
            r = p.add_run(text)
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.name = font
            rpr_ = r._element.get_or_add_rPr()
            rf2 = rpr_.find(qn("w:rFonts"))
            if rf2 is None:
                rf2 = rpr_.makeelement(qn("w:rFonts"), {})
                rpr_.append(rf2)
            rf2.set(qn("w:eastAsia"), font)
        return p

    # ---- 封面 ----
    para(
        title,
        size=24,
        bold=True,
        font="Noto Sans CJK SC",
        space_before=140,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    para(
        version,
        size=13,
        font="Noto Sans CJK SC",
        space_before=14,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    head = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    total_lines = sum(expand(f)[1] for f in files)
    meta = [
        f"仓库：{REPO}",
        f"HEAD：{head}",
        f"版本：{version}",
        f"文件数：{len(files)}　源码总行数：{total_lines}",
        "版式：A4 / Consolas 7.5pt / 行号连续 / 每文件独立起页",
        "用途：代码评审与存档打印件（不可编辑副本，改动请回到 Git 仓库）",
    ]
    for i, m in enumerate(meta):
        para(
            m,
            size=11,
            font="Noto Sans CJK SC",
            space_before=(40 if i == 0 else 4),
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )

    # ---- 目录 ----
    d.add_page_break()
    para("文件清单", size=16, bold=True, font="Noto Sans CJK SC", space_after=8)
    para(
        "说明：起始页取自 A4 渲染的真实页码；每页页脚为连续编号。",
        size=9,
        font="Noto Sans CJK SC",
        space_after=6,
    )
    table = d.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    hdr = ["#", "路径", "行数", "起始页"]
    for i, h in enumerate(hdr):
        cell = table.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.font.size = Pt(9)
        r.font.bold = True
        r.font.name = "Noto Sans CJK SC"
    for idx, f in enumerate(files, 1):
        rel = f.relative_to(REPO).as_posix()
        _, n = expand(f)
        row = table.add_row()
        vals = [str(idx), rel, str(n), ("—" if pages is None else pages.get(rel, "—"))]
        for i, v in enumerate(vals):
            cell = row.cells[i]
            cell.text = ""
            r = cell.paragraphs[0].add_run(v)
            r.font.size = Pt(9)
            r.font.name = FONT_MONO

    # ---- 正文：逐文件 ----
    for f in files:
        rel = f.relative_to(REPO).as_posix()
        lines, n = expand(f)
        # 文件头块
        para(f"文件：{rel}", size=10, bold=True, space_before=0, page_break=True)
        para(
            f"行数：{n}　SHA256(16)：{sha16(f)}　打印日期：2026-11-18",
            size=8,
            font="Noto Sans CJK SC",
        )
        p = para("", size=4, space_after=2)
        pPr = p._p.get_or_add_pPr()
        borders = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "404040")
        borders.append(bottom)
        pPr.append(borders)

        for lineno, line in enumerate(lines, 1):
            chunks = wrap(line)
            for k, chunk in enumerate(chunks):
                num = f"{lineno:5d}" if k == 0 else " " * 5
                p = d.add_paragraph()
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = Pt(9)
                p.paragraph_format.first_line_indent = Pt(0)
                r1 = p.add_run(num + "  ")
                r1.font.size = Pt(7.5)
                r1.font.name = FONT_MONO
                r1.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
                r2 = p.add_run(chunk if chunk else " ")
                r2.font.size = Pt(7.5)
                r2.font.name = FONT_MONO

    # ---- 页眉页脚 ----
    hp = sec.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run(f"{title} {version}")
    r.font.size = Pt(8)
    r.font.name = "Noto Sans CJK SC"
    r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    pPr = hp._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "BFBFBF")
    borders.append(bottom)
    pPr.append(borders)

    fp = sec.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("第 ")
    fr.font.size = Pt(8)
    fr.font.name = "Noto Sans CJK SC"
    for expr, cached in ((" PAGE ", "1"), (" NUMPAGES ", "1")):
        run = fp.add_run()
        run.font.size = Pt(8)
        b = OxmlElement("w:fldChar")
        b.set(qn("w:fldCharType"), "begin")
        i = OxmlElement("w:instrText")
        i.set(qn("xml:space"), "preserve")
        i.text = expr
        s = OxmlElement("w:fldChar")
        s.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t")
        t.text = cached
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), "end")
        for el in (b, i, s, t, e):
            run._r.append(el)
        mid = fp.add_run(" 页 / 共 " if expr == " PAGE " else " 页")
        mid.font.size = Pt(8)
        mid.font.name = "Noto Sans CJK SC"

    out.parent.mkdir(parents=True, exist_ok=True)
    d.save(str(out))
    return {"files": len(files), "source_lines": total_lines}


def to_pdf(docx_path: Path, outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "soffice",
            "--headless",
            "-env:UserInstallation=file:///tmp/lo-prof-srcprint",
            "--convert-to",
            "pdf",
            "--outdir",
            str(outdir),
            str(docx_path),
        ],
        check=True,
        capture_output=True,
        timeout=1800,
    )
    pdf = outdir / (docx_path.stem + ".pdf")
    if not pdf.exists():
        raise RuntimeError("pdf not produced")
    return pdf


def pdf_pages(pdf: Path) -> int:
    out = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    m = re.search(r"^Pages:\s+(\d+)$", out, re.M)
    return int(m.group(1)) if m else -1


def find_start_pages(pdf: Path, rels: list[str], pages: int) -> dict[str, str]:
    found: dict[str, str] = {}
    for i in range(1, pages + 1):
        txt = subprocess.run(
            ["pdftotext", "-f", str(i), "-l", str(i), str(pdf), "-"],
            capture_output=True,
            text=True,
        ).stdout
        flat = re.sub(r"\s+", "", txt)
        for rel in rels:
            if rel in found:
                continue
            if re.sub(r"\s+", "", "文件：" + rel) in flat:
                found[rel] = str(i)
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="deliverables/02-fusion-terms-源代码打印版.docx")
    ap.add_argument("--title", default="fusion-terms 源代码打印版")
    ap.add_argument("--version", default="v2026.11.08")
    ap.add_argument("--stats", default="deliverables/src/SRC-PRINT-STATS.json")
    ap.add_argument("--no-pass2", action="store_true")
    a = ap.parse_args()

    out = REPO / a.out
    files = gather()
    if not files:
        print("no files gathered", file=sys.stderr)
        return 1
    rels = [f.relative_to(REPO).as_posix() for f in files]

    stats = build_docx(files, out, a.title, a.version, None)
    pdf1 = to_pdf(out, BUILD / "srcprint")
    n1 = pdf_pages(pdf1)
    sp1 = find_start_pages(pdf1, rels, n1)

    result = {
        "docx": str(out),
        "files": stats["files"],
        "source_lines": stats["source_lines"],
        "pages_pass1": n1,
        "toc_hits_pass1": len(sp1),
        "toc_total": len(rels),
    }
    if not a.no_pass2:
        build_docx(files, out, a.title, a.version, sp1)
        pdf2 = to_pdf(out, BUILD / "srcprint")
        n2 = pdf_pages(pdf2)
        sp2 = find_start_pages(pdf2, rels, n2)
        stable = (n1 == n2) and (sp1 == sp2)
        result.update({"pages": n2, "toc_hits": len(sp2), "stable": stable})
        if not stable:
            build_docx(files, out, a.title, a.version, sp2)
            pdf3 = to_pdf(out, BUILD / "srcprint")
            n3 = pdf_pages(pdf3)
            sp3 = find_start_pages(pdf3, rels, n3)
            result.update(
                {"pages": n3, "toc_hits": len(sp3), "stable": (sp2 == sp3 and n2 == n3)}
            )
    else:
        result.update({"pages": n1, "toc_hits": len(sp1)})

    result["pdf"] = str(pdf1.parent / (out.stem + ".pdf"))
    result["sha256_per_file"] = {
        f.relative_to(REPO).as_posix(): sha16(f) for f in files
    }
    result["line_counts_per_file"] = {
        f.relative_to(REPO).as_posix(): expand(f)[1] for f in files
    }
    Path(REPO / a.stats).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: v
                for k, v in result.items()
                if k not in ("sha256_per_file", "line_counts_per_file")
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
