#!/usr/bin/env python3
r"""md → docx 排版构建器（fusion-terms 文档工程）

用法:
  python3 deliverables/build_docx.py \
      --src deliverables/src/manual \        # 目录（按文件名排序）或单个 .md
      --out deliverables/01-...docx \
      --title "fusion-terms 用户使用说明书" \
      --meta  "版本 v2026.11.08 · 编制 2026-11-18 · 内部使用" \
      --toc-level 1 --two-pass

流程: 合并 md → 插入封面与目录(占位页) → pandoc(--reference-doc) → python-docx 后处理
      (A4/页边距/字体/首行缩进/图宽收敛/页眉页脚域代码) → soffice 转 pdf → 反查各章真实页码
      → 第二遍写回页码 → 再转 pdf 校验页码未漂移。
退出码: 0 成功；2 图片缺失或页码不收敛（已降级为无页码说明）。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path("/home/gw/opt/fusion-terms")
FIGDIR = REPO / "deliverables" / "figures"
BUILD = REPO / "deliverables" / "build"

FONT_SERIF = "宋体"  # 正文（收件人机器必有）
FONT_SANS = "宋体"  # 标题/图表题
FONT_MONO = "Consolas"  # 代码
FONT_LATIN = "Times New Roman"  # 西文正文


# ---------------------------------------------------------------- md 合并
def collect_md(src: Path) -> list[Path]:
    if src.is_file():
        return [src]
    allmd = sorted(p for p in src.glob("*.md") if p.is_file())
    parts = [p for p in allmd if p.name.startswith("part-")]
    return parts if parts else allmd


def merge(files: list[Path]) -> str:
    chunks = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        # 图片相对路径统一收敛到绝对路径（子代理写的是 ../figures/...）
        text = re.sub(
            r"!\[([^\]]*)\]\(([^)]*figures/[^)]+)\)",
            lambda m: f"![{m.group(1)}]({(FIGDIR / Path(m.group(2)).name).as_posix()})",
            text,
        )
        chunks.append(text)
    return normalize_tables("\n\n".join(chunks))


def h1_titles(md: str) -> list[str]:
    """只取真标题：先剔除围栏代码块（代码里的 `# 注释` 不是标题）。"""
    stripped = re.sub(r"```.*?```", "", md, flags=re.S)
    return [m.group(1).strip() for m in re.finditer(r"^#\s+(.+)$", stripped, re.M)]


def normalize_tables(md: str) -> str:
    """在“表题/正文紧贴表格”处补空行，使 pandoc 把竖线表识别为表格（跳过围栏代码块）。"""
    out: list[str] = []
    fence = None
    for line in md.split("\n"):
        stripped = line.strip()
        if stripped.startswith("```"):
            fence = None if fence else "```"
            out.append(line)
            continue
        if fence is None and stripped.startswith("|") and out:
            prev = out[-1]
            if prev.strip() and not prev.lstrip().startswith("|"):
                out.append("")
        out.append(line)
    return "\n".join(out)


def make_front(
    title: str, meta: str, entries: list[str], pages: dict[str, str] | None
) -> str:
    """封面 + 目录。目录用 markdown 表；页码占位与写回都是同一张表，行数不变 → 版式稳定。"""
    rows = ["|  |  |", "|---|---|"]
    for t in entries:
        page = "—" if pages is None else pages.get(t, "—")
        rows.append(f"| {t} | {page} |")
    toc = "\n".join(rows)
    return (
        f'::: {{custom-style="CoverTitle"}}\n{title}\n:::\n\n'
        f'::: {{custom-style="CoverMeta"}}\n{meta}\n:::\n\n'
        "```{=openxml}\n"
        '<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n'
        "```\n\n"
        f"## 目录\n\n{toc}\n\n"
        "```{=openxml}\n"
        '<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n'
        "```\n\n"
    )


# ---------------------------------------------------------------- 参考样式
def build_reference() -> Path:
    BUILD.mkdir(parents=True, exist_ok=True)
    ref = BUILD / "ref.docx"
    if ref.exists():
        return ref
    raw = subprocess.run(
        ["pandoc", "--print-default-data-file", "reference.docx"],
        capture_output=True,
        check=True,
    ).stdout
    tmp = BUILD / "ref-raw.docx"
    tmp.write_bytes(raw)

    import docx
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    d = docx.Document(str(tmp))

    def setfont(style, name, size, bold=False, color=None, mono=False):
        style.font.name = name
        style.font.size = Pt(size)
        style.font.bold = bold
        if color:
            style.font.color.rgb = RGBColor(*color)
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rFonts"
        )
        if rfonts is None:
            from docx.oxml.ns import qn

            rfonts = rpr.makeelement(qn("w:rFonts"), {})
            rpr.append(rfonts)
        from docx.oxml.ns import qn

        rfonts.set(qn("w:eastAsia"), name)
        latin = name if name == FONT_MONO else FONT_LATIN
        rfonts.set(qn("w:ascii"), latin)
        rfonts.set(qn("w:hAnsi"), latin)
        if mono:
            rfonts.set(qn("w:cs"), name)

    def spacing(style, before=0, after=6, line=None):
        pf = style.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        if line:
            pf.line_spacing = line

    setfont(d.styles["Normal"], FONT_SERIF, 10.5)
    spacing(d.styles["Normal"], 0, 0, 1.45)
    d.styles["Normal"].paragraph_format.first_line_indent = Pt(21)

    setfont(d.styles["Body Text"], FONT_SERIF, 10.5)
    d.styles["Body Text"].paragraph_format.first_line_indent = Pt(21)
    spacing(d.styles["Body Text"], 0, 4, 1.45)
    setfont(d.styles["First Paragraph"], FONT_SERIF, 10.5)
    d.styles["First Paragraph"].paragraph_format.first_line_indent = Pt(21)
    spacing(d.styles["First Paragraph"], 0, 4, 1.45)

    setfont(d.styles["Heading 1"], FONT_SANS, 18, bold=True, color=(0x1F, 0x38, 0x64))
    spacing(d.styles["Heading 1"], 6, 14, 1.2)
    setfont(d.styles["Heading 2"], FONT_SANS, 14, bold=True, color=(0x1F, 0x38, 0x64))
    spacing(d.styles["Heading 2"], 12, 8, 1.25)
    setfont(d.styles["Heading 3"], FONT_SANS, 12, bold=True, color=(0x2E, 0x2E, 0x2E))
    spacing(d.styles["Heading 3"], 10, 6, 1.25)
    for h in ("Heading 4", "Heading 5"):
        setfont(d.styles[h], FONT_SANS, 10.5, bold=True)
        spacing(d.styles[h], 8, 4, 1.3)

    # pandoc 的 reference.docx 里没有 Source Code 段落样式，缺则自建
    if "Source Code" not in [x.name for x in d.styles]:
        from docx.enum.style import WD_STYLE_TYPE

        st = d.styles.add_style("Source Code", WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = d.styles["Normal"]
    setfont(d.styles["Source Code"], FONT_MONO, 8.5, mono=True)
    d.styles["Source Code"].paragraph_format.first_line_indent = Pt(0)
    spacing(d.styles["Source Code"], 2, 2, 1.0)

    setfont(d.styles["Image Caption"], FONT_SANS, 9.5, color=(0x40, 0x40, 0x40))
    d.styles["Image Caption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    spacing(d.styles["Image Caption"], 2, 12, 1.15)
    if "Caption" in [s.name for s in d.styles]:
        setfont(d.styles["Caption"], FONT_SANS, 9.5, color=(0x40, 0x40, 0x40))
        d.styles["Caption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 自定义封面样式
    for nm, size, bold in (("CoverTitle", 30, True), ("CoverMeta", 12, False)):
        if nm not in [s.name for s in d.styles]:
            from docx.enum.style import WD_STYLE_TYPE

            st = d.styles.add_style(nm, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = d.styles["Normal"]
            setfont(st, FONT_SANS, size, bold=bold)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            st.paragraph_format.first_line_indent = Pt(0)
            st.paragraph_format.space_before = Pt(90 if nm == "CoverTitle" else 18)

    # 去掉 Normal 上的首行缩进对表格/代码的污染由后处理兜底
    d.save(str(ref))
    return ref


# ---------------------------------------------------------------- 后处理
def postprocess(path: Path, title: str) -> dict:
    import docx
    from docx.shared import Cm, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    d = docx.Document(str(path))
    sec = d.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(2.6)
    sec.right_margin = Cm(2.6)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)

    usable = Cm(21.0 - 2.6 - 2.6)  # 15.8 cm

    # 图片宽度收敛 + 居中
    n_img, n_clamped = 0, 0
    for shape in d.inline_shapes:
        n_img += 1
        if shape.width > usable:
            ratio = usable / shape.width
            shape.width = int(usable)
            shape.height = int(shape.height * ratio)
            n_clamped += 1

    # 每章另起一页
    for p in d.paragraphs:
        if p.style.name == "Heading 1":
            p.paragraph_format.page_break_before = True

    # 正文首行缩进 / 表格内文本取消缩进
    for p in d.paragraphs:
        if p.style.name in ("Body Text", "First Paragraph", "Normal"):
            pf = p.paragraph_format
            pf.first_line_indent = Pt(21)
            if pf.line_spacing is None:
                pf.line_spacing = 1.45
    for t in d.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent = Pt(0)
                    p.paragraph_format.space_after = Pt(1)
                    for r in p.runs:
                        r.font.size = Pt(9)
                        r.font.name = FONT_SERIF
                        if (
                            r._element.rPr is not None
                            and r._element.rPr.rFonts is not None
                        ):
                            r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_SERIF)
        # 表头行加粗 + 底纹
        try:
            hdr = t.rows[0]
            for cell in hdr.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        r.font.bold = True
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:fill"), "EDF1F7")
                cell._tc.get_or_add_tcPr().append(shd)
        except Exception:
            pass

    # 表头行重复（跨页）
    for t in d.tables:
        try:
            tr = t.rows[0]._tr
            trPr = tr.get_or_add_trPr()
            tblHeader = OxmlElement("w:tblHeader")
            tblHeader.set(qn("w:val"), "true")
            trPr.append(tblHeader)
        except Exception:
            pass

    # 代码块：浅灰底 + 左侧竖线（读起来像"片段"，不像正文）
    for p in d.paragraphs:
        if p.style.name != "Source Code":
            continue
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F5F8")
        pPr.append(shd)
        borders = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "12")
        left.set(qn("w:space"), "6")
        left.set(qn("w:color"), "9DB4CB")
        borders.append(left)
        pPr.append(borders)

    # 表格：固定布局 + 列宽分配（首列 22%，其余均分）
    for t in d.tables:
        try:
            t.autofit = False
            tblPr = t._tbl.tblPr
            layout = OxmlElement("w:tblLayout")
            layout.set(qn("w:type"), "fixed")
            tblPr.append(layout)
            cols = len(t.columns)
            first = int(usable * 0.22)
            rest = int((usable - first) / max(cols - 1, 1))
            for row in t.rows:
                for idx, cell in enumerate(row.cells):
                    cell.width = first if idx == 0 else rest
        except Exception:
            pass

    # 页眉
    hp = sec.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = hp.add_run(title)
    run.font.size = Pt(9)
    run.font.name = FONT_SANS
    run.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    if run._element.rPr is not None and run._element.rPr.rFonts is not None:
        run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_SANS)
    pPr = hp._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "BFBFBF")
    borders.append(bottom)
    pPr.append(borders)

    # 页脚：第 X 页 / 共 Y 页
    fp = sec.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def add_text(txt):
        r = fp.add_run(txt)
        r.font.size = Pt(9)
        r.font.name = FONT_SERIF
        return r

    def add_field(expr):
        r = fp.add_run()
        r.font.size = Pt(9)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = expr
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        txt = OxmlElement("w:t")
        txt.text = "1"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        for el in (fld_begin, instr, fld_sep, txt, fld_end):
            r._r.append(el)

    add_text("第 ")
    add_field(" PAGE ")
    add_text(" 页 / 共 ")
    add_field(" NUMPAGES ")
    add_text(" 页")

    # 目录表：无边框、无底纹、页码右对齐（读者看到的是目录，不是表格）
    if d.tables:
        toc = d.tables[0]
        tblPr = toc._tbl.tblPr
        old = tblPr.find(qn("w:tblBorders"))
        if old is not None:
            tblPr.remove(old)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "auto")
            borders.append(el)
        tblPr.append(borders)
        if len(toc.rows) > 1 and not any(c.text.strip() for c in toc.rows[0].cells):
            tr = toc.rows[0]._tr
            tr.getparent().remove(tr)
        for row in toc.rows:
            for cell in row.cells:
                tcPr = cell._tc.get_or_add_tcPr()
                shd = tcPr.find(qn("w:shd"))
                if shd is not None:
                    tcPr.remove(shd)
            for par in row.cells[-1].paragraphs:
                from docx.enum.text import WD_ALIGN_PARAGRAPH as _WA

                par.alignment = _WA.RIGHT

    # 统一西文字体：除 Consolas 之外的 run，ascii/hAnsi 一律 Times New Roman（R2）
    def _sweep(container):
        for r in container.runs:
            rpr = r._element.find(qn("w:rPr"))
            if rpr is None:
                continue
            rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                continue
            if rf.get(qn("w:ascii")) == FONT_MONO or rf.get(qn("w:hAnsi")) == FONT_MONO:
                continue
            rf.set(qn("w:ascii"), FONT_LATIN)
            rf.set(qn("w:hAnsi"), FONT_LATIN)

    for par in d.paragraphs:
        _sweep(par)
    for tbl in d.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    _sweep(par)
    for sec_ in d.sections:
        for par in sec_.header.paragraphs + sec_.footer.paragraphs:
            _sweep(par)

    d.save(str(path))
    return {"images": n_img, "clamped": n_clamped}


# ---------------------------------------------------------------- 渲染与页码
def to_pdf(docx_path: Path, outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    prof_home = Path("/home/gw/opt/fusion-terms/.dsh/tmp/lo")
    prof_home.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "soffice",
            "--headless",
            f"-env:UserInstallation=file://{prof_home}/.lo",
            "--convert-to",
            "pdf",
            "--outdir",
            str(outdir),
            str(docx_path),
        ],
        check=True,
        capture_output=True,
        timeout=900,
        env={"HOME": str(prof_home), "PATH": "/usr/bin:/bin:/usr/local/bin"},
    )
    pdf = outdir / (docx_path.stem + ".pdf")
    if not pdf.exists():
        raise RuntimeError("pdf not produced: " + str(pdf))
    return pdf


def pdf_pages(pdf: Path) -> int:
    out = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    m = re.search(r"^Pages:\s+(\d+)$", out, re.M)
    return int(m.group(1)) if m else -1


def heading_pages(
    pdf: Path, headings: list[str], pages: int, title: str = ""
) -> dict[str, str]:
    """章标题总是另起页（Heading 1 设了 page_break_before），
    因此"某页第一行非页眉文字就是该章标题"。用这条结构不变量反查，比全文搜索可靠：
    目录表里也有标题文本，全文搜索会误命中。"""
    found: dict[str, str] = {}
    heads_flat = [(h, re.sub(r"\s+", "", h)) for h in headings]
    for i in range(1, pages + 1):
        txt = subprocess.run(
            ["pdftotext", "-layout", "-f", str(i), "-l", str(i), str(pdf), "-"],
            capture_output=True,
            text=True,
        ).stdout
        for line in txt.splitlines():
            flat = re.sub(r"\s+", "", line)
            if not flat:
                continue
            if title and re.sub(r"\s+", "", title) in flat:
                continue  # 页眉
            for h, hf in heads_flat:
                if h in found:
                    continue
                if hf and flat.startswith(hf[: min(len(hf), 12)]):
                    found[h] = str(i)
            break  # 只看该页第一个有内容的非页眉行
    return found


# ---------------------------------------------------------------- 主流程
def build_once(
    src: Path,
    out: Path,
    title: str,
    meta: str,
    toc_level: int,
    pages: dict[str, str] | None,
    td: Path,
) -> tuple[Path, list[str]]:
    md = merge(collect_md(src))
    entries = h1_titles(md)
    front = make_front(title, meta, entries, pages)
    merged = td / "merged.md"
    merged.write_text(front + "\n" + md, encoding="utf-8")

    ref = build_reference()
    cmd = [
        "pandoc",
        str(merged),
        "-o",
        str(out),
        "--reference-doc",
        str(ref),
        "--from",
        "markdown-smart",
        "--resource-path",
        str(FIGDIR.parent),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    postprocess(out, title)
    return out, entries


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--meta", default="")
    ap.add_argument("--toc-level", type=int, default=1)
    ap.add_argument("--two-pass", action="store_true")
    ap.add_argument("--stats", default="")
    a = ap.parse_args()

    src = Path(a.src)
    if not src.is_absolute():
        src = REPO / src
    out = Path(a.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)

    missing = []
    md = merge(collect_md(src))
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", md):
        p = Path(m.group(1))
        if not p.exists():
            missing.append(p.name)

    with tempfile.TemporaryDirectory() as tdname:
        td = Path(tdname)
        # pass 1（占位页码）
        out1, entries = build_once(src, out, a.title, a.meta, a.toc_level, None, td)
        pdf1 = to_pdf(out1, BUILD / "render")
        n1 = pdf_pages(pdf1)

        result = {
            "src": str(src),
            "out": str(out),
            "title": a.title,
            "headings": len(entries),
            "pages_pass1": n1,
            "missing_images": missing,
            "pass": 1,
        }
        if not a.two_pass:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if a.stats:
                Path(a.stats).write_text(
                    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            return 0 if not missing else 2

        # pass 2（真实页码）
        hp = heading_pages(pdf1, entries, n1, title=a.title)
        result["page_map_pass1"] = hp
        out2, _ = build_once(src, out, a.title, a.meta, a.toc_level, hp, td)
        pdf2 = to_pdf(out2, BUILD / "render")
        n2 = pdf_pages(pdf2)
        hp2 = heading_pages(pdf2, entries, n2, title=a.title)

        stable = (hp == hp2) and (n1 == n2)
        result.update(
            {
                "pages": n2,
                "pass": 2,
                "page_map": hp2,
                "stable": stable,
                "pages_pass1": n1,
            }
        )
        if not stable:
            # 页码漂移：重算一次；仍漂移则降级为「无页码」表述
            out3, _ = build_once(src, out, a.title, a.meta, a.toc_level, hp2, td)
            pdf3 = to_pdf(out3, BUILD / "render")
            n3 = pdf_pages(pdf3)
            hp3 = heading_pages(pdf3, entries, n3, title=a.title)
            if hp2 == hp3 and n2 == n3:
                result.update(
                    {"pages": n3, "page_map": hp3, "stable": True, "iterated": True}
                )
            else:
                build_once(src, out, a.title, a.meta, a.toc_level, None, td)
                result.update(
                    {"stable": False, "pages": pdf_pages(to_pdf(out, BUILD / "render"))}
                )
        result["pages"] = (
            pdf_pages(out.with_suffix(".docx")) if False else result["pages"]
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if a.stats:
            Path(a.stats).write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
    return 0 if (not missing and result.get("stable")) else 2


if __name__ == "__main__":
    sys.exit(main())
