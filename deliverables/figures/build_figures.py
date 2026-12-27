#!/usr/bin/env python3
"""fusion-terms 说明书配图生成器（8 张技术示意图）。

风格：白底、无图内标题、语义色固定（数据=蓝 / 人工裁决=橙 / 门禁校验=绿 / 风险回滚=红灰）。
运行：MPLCONFIGDIR=/tmp python3 deliverables/figures/build_figures.py
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle, Rectangle

OUT = Path("/home/gw/opt/fusion-terms/deliverables/figures")
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
CJK_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FP = FontProperties(fname=CJK)
FPB = FontProperties(fname=CJK_B)

BLUE = "#1f4e79"
BLUE_L = "#dce8f3"
ORANGE = "#b4611a"
ORANGE_L = "#fbe6d4"
GREEN = "#2e6b4f"
GREEN_L = "#dbeae1"
RED = "#8c2f2f"
RED_L = "#f2dede"
GREY = "#4d4d4d"
GREY_L = "#f2f2f2"

plt.rcParams["font.family"] = FP.get_name()


def new(w=9.2, h=4.6, xmax=100, ymax=50):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    return fig, ax


def box(
    ax,
    x,
    y,
    w,
    h,
    text,
    fc="#ffffff",
    ec=BLUE,
    fs=8.4,
    bold=False,
    r=1.2,
    lw=1.1,
    tc="#111111",
):
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.2,rounding_size={r}",
        linewidth=lw,
        edgecolor=ec,
        facecolor=fc,
        zorder=2,
    )
    ax.add_patch(p)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fs,
        color=tc,
        zorder=3,
        fontproperties=(FPB if bold else FP),
        linespacing=1.5,
    )
    return p


def label(ax, x, y, text, fs=7.0, color=GREY, ha="left", bold=False):
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va="center",
        fontsize=fs,
        color=color,
        fontproperties=(FPB if bold else FP),
        linespacing=1.4,
    )


def arrow(ax, x1, y1, x2, y2, color=GREY, style="-|>", lw=1.3, ls="-"):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle=style,
            mutation_scale=11,
            color=color,
            linewidth=lw,
            linestyle=ls,
            zorder=1,
            shrinkA=2,
            shrinkB=2,
        )
    )


def save(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"{name}\t{p.stat().st_size / 1024:.0f} KB")


# ------------------------------------------------------------------ fig01
def fig01():
    fig, ax = new(9.2, 5.6, 100, 60)
    ax.add_patch(Rectangle((1, 1), 98, 58, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        57.2,
        "fusion-terms 分层：外部语料 → 候选 → 人工裁决 → 产物 → 下游消费",
        fs=7.2,
        color="#666666",
    )

    layers = [
        (
            47.0,
            "① 外部语料  sources/",
            "pdf2md 输出 Markdown｜按 exclude_globs 排除 *.qa_report.md / *.autofix.md",
            BLUE_L,
            BLUE,
            None,
        ),
        (
            37.0,
            "② 候选提取  pipeline.extract_candidates",
            "candidates_zh.tsv / candidates_en.tsv（频次 + 上下文，不直接入库）",
            BLUE_L,
            BLUE,
            None,
        ),
        (
            27.0,
            "③ 人工审定  terms/",
            "allowlist_zh·en｜denylist｜synonyms.tsv｜proper_names.txt（专名台账）",
            ORANGE_L,
            ORANGE,
            "人是最终裁决者：候选不进词表",
        ),
        (
            17.0,
            "④ 生成与导出  pipeline/",
            "build_terms｜export_registry｜generate_dict_yaml｜release_pack",
            BLUE_L,
            BLUE,
            None,
        ),
        (
            7.0,
            "⑤ 产物  artifacts/",
            "domain_terms.txt｜translation_dict｜query_expansions｜vale｜manifest",
            GREEN_L,
            GREEN,
            "运行期离线门禁：只读本地文件",
        ),
    ]
    for y, title, sub, fc, ec, tag in layers:
        box(ax, 4, y, 92, 7.4, "", fc=fc, ec=ec)
        label(ax, 6, y + 5.2, title, fs=9.0, color=ec, bold=True)
        label(ax, 6, y + 2.2, sub, fs=6.5, color="#333333")
        if tag:
            label(ax, 94, y + 5.2, tag, fs=6.6, color=ec, bold=True, ha="right")

    for y in [47.0, 37.0, 27.0, 17.0]:
        arrow(ax, 50, y - 0.3, 50, y - 2.4, color=BLUE, lw=1.8)

    # 下游消费：自 ⑤ 向下扇出
    chips = [
        "聚变自动翻译",
        "双语资料检索",
        "Rime 词库",
        "Vale 术语检查",
        "知识图谱",
        "OCR 质量",
    ]
    xs = [4 + i * 15.4 for i in range(6)]
    for x, t in zip(xs, chips, strict=False):
        box(ax, x, 1.4, 14.0, 3.6, t, fc="#ffffff", ec=GREY, fs=6.6)
        arrow(ax, x + 7.0, 6.7, x + 7.0, 5.2, color=GREY, lw=1.0)
    save(fig, "fig01-architecture.png")


# ------------------------------------------------------------------ fig02
def fig02():
    fig, ax = new(9.2, 4.4, 100, 46)
    ax.add_patch(Rectangle((1, 1), 98, 44, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        43.2,
        "从语料到发布包的单向数据流（每步产物可复算）",
        fs=7.2,
        color="#666666",
    )

    stages = [
        (2.0, "Markdown 语料", "sources/\nconfig[sources].root"),
        (17.0, "候选词表", "candidates_zh.tsv\ncandidates_en.tsv"),
        (32.0, "审阅包", "review_pack\n分批·按频次"),
        (47.0, "审定清单", "allowlist / denylist\nsynonyms / proper_names"),
        (62.0, "最终词表", "domain_terms.txt"),
        (77.0, "导出与发布", "translation_dict\nquery_expansions / vale"),
    ]
    for i, (x, t1, t2) in enumerate(stages):
        fc = ORANGE_L if i == 3 else BLUE_L
        ec = ORANGE if i == 3 else BLUE
        box(ax, x, 27, 14, 9.5, "", fc=fc, ec=ec)
        label(ax, x + 7, 34.4, t1, fs=7.8, color=ec, bold=True, ha="center")
        label(
            ax,
            x + 7,
            31.0,
            t2.replace("\n", " / "),
            fs=6.0,
            color="#333333",
            ha="center",
        )
        if i < len(stages) - 1:
            arrow(ax, x + 14.3, 31.6, x + 16.6, 31.6, color=BLUE, lw=1.3)

    mods = [
        ("pipeline.extract_candidates", 2.0, 13),
        ("pipeline.review_pack", 32.0, 13),
        ("pipeline.apply_decisions", 47.0, 13),
        ("pipeline.build_terms", 62.0, 13),
        ("pipeline.export_registry / release_pack", 77.0, 13),
    ]
    for m, x, w in mods:
        box(ax, x, 11.5, w, 5.2, m, fc="#ffffff", ec=GREY, fs=6.4)
        arrow(ax, x + w / 2, 17.0, x + 7, 26.6, color=GREY, lw=0.9, ls=":")

    label(
        ax,
        2.0,
        7.0,
        "红线：候选 ≠ 词表。只有人工审定过的 terms/ 参与 build_terms；发布包必须带 manifest(sha256+计数)。",
        fs=7.0,
        color=RED,
        bold=True,
    )
    label(
        ax,
        2.0,
        3.6,
        "可复现：同 tag + 同语料 → 同产物（确定性排序、原子写、严格 UTF-8）。",
        fs=7.0,
        color=GREY,
    )
    save(fig, "fig02-pipeline-dataflow.png")


# ------------------------------------------------------------------ fig03
def fig03():
    fig, ax = new(9.2, 4.9, 100, 52)
    ax.add_patch(Rectangle((1, 1), 98, 50, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        49.2,
        "Registry 四表即图模型：概念节点、别名边、证据边、定义属性",
        fs=7.2,
        color="#666666",
    )

    box(ax, 36, 20, 28, 13, "", fc=BLUE_L, ec=BLUE)
    label(
        ax,
        50,
        29.6,
        "concepts.tsv（概念节点）",
        fs=8.6,
        color=BLUE,
        bold=True,
        ha="center",
    )
    label(
        ax,
        50,
        24.6,
        "concept_id · category · preferred_zh / en / abbr · status",
        fs=6.2,
        color="#333333",
        ha="center",
    )

    # aliases
    box(ax, 3, 36, 30, 11, "", fc=ORANGE_L, ec=ORANGE)
    label(
        ax,
        18,
        43.4,
        "aliases.tsv（别名 → 概念 边）",
        fs=8.0,
        color=ORANGE,
        bold=True,
        ha="center",
    )
    label(
        ax,
        18,
        39.0,
        "alias · concept_id · lang · kind · comment",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    kinds = ["preferred", "alias", "deprecated", "forbidden"]
    kcol = [BLUE, GREY, "#8a6a00", RED]
    for i, (k, c) in enumerate(zip(kinds, kcol, strict=False)):
        box(ax, 3 + i * 7.5, 32.0, 7.0, 2.9, k, fc="white", ec=c, fs=5.6, tc=c)
    arrow(ax, 30.6, 33.4, 38.5, 26.0, color=ORANGE, lw=1.5)

    # evidence
    box(ax, 3, 12, 30, 11, "", fc=GREEN_L, ec=GREEN)
    label(
        ax,
        18,
        19.4,
        "evidence.tsv（概念 → 证据 边）",
        fs=8.0,
        color=GREEN,
        bold=True,
        ha="center",
    )
    label(
        ax,
        18,
        15.2,
        "concept_id · source · quote · added_by · added_at",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 30.6, 17.5, 38.5, 23.0, color=GREEN, lw=1.5)

    # definitions
    box(ax, 67, 36, 30, 11, "", fc=GREY_L, ec=GREY)
    label(
        ax,
        82,
        43.4,
        "definitions.tsv（定义属性）",
        fs=8.0,
        color=GREY,
        bold=True,
        ha="center",
    )
    label(
        ax,
        82,
        39.0,
        "concept_id · lang · definition · source",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 69.4, 33.4, 61.5, 26.0, color=GREY, lw=1.5)

    # exports
    box(ax, 67, 12, 30, 11, "", fc=BLUE_L, ec=BLUE)
    label(ax, 82, 19.4, "投影到消费方格式", fs=8.0, color=BLUE, bold=True, ha="center")
    label(
        ax,
        82,
        15.2,
        "translation_dict · query_expansions · tag_rules · vale",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 69.4, 17.5, 61.5, 23.0, color=BLUE, lw=1.5)
    arrow(ax, 64.4, 26.0, 69.4, 21.0, color=BLUE, lw=1.1, ls=":")

    label(
        ax,
        36,
        8.4,
        "约束：alias 唯一归属一个 concept_id；forbidden 用于纠错替换；evidence 支撑 preferred 形式；definitions 仅为属性、不参与并表。",
        fs=6.9,
        color="#333333",
    )
    save(fig, "fig03-registry-model.png")


# ------------------------------------------------------------------ fig04
def fig04():
    fig, ax = new(9.2, 4.9, 100, 52)
    ax.add_patch(Rectangle((1, 1), 98, 50, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        49.0,
        "审定迭代循环：每轮都从语料重算候选，把人的裁决沉淀回 terms/",
        fs=7.2,
        color="#666666",
    )

    cx, cy, r = 46, 26, 15.5
    ax.add_patch(Circle((cx, cy), r, fill=False, ec="#c8d6e5", lw=1.0, ls=":"))
    steps = [
        ("① 提取候选\n频率 + 上下文", 46, 46.5, ORANGE),
        ("② 分批审阅\nreview_pack", 72, 38.0, ORANGE),
        ("③ 逐条裁决\nallow / deny / synonym", 76, 15.0, ORANGE),
        ("④ 回写清单\napply_decisions", 46, 5.5, BLUE),
        ("⑤ 重建与导出\nbuild_terms / export", 18, 15.0, BLUE),
        ("⑥ 复盘指标\n覆盖率 / 冲突数", 18, 38.0, BLUE),
    ]
    for t, x, y, c in steps:
        box(
            ax,
            x - 11,
            y - 4.4,
            22,
            8.8,
            t,
            fc=(ORANGE_L if c == ORANGE else BLUE_L),
            ec=c,
            fs=7.0,
        )
    for (_, x1, y1, _), (_, x2, y2, _) in zip(
        steps, steps[1:] + steps[:1], strict=True
    ):
        arrow(ax, x1, y1, x2, y2, color="#8fa8c0", lw=1.4, style="-|>")
    label(
        ax, 46, 26.4, "先高精度、后扩召回", fs=8.8, color=BLUE, bold=True, ha="center"
    )
    label(ax, 46, 22.4, "误收的代价 > 漏收的代价", fs=7.0, color=GREY, ha="center")
    label(
        ax,
        46,
        19.6,
        "每轮判据：误收率 ↓、覆盖率 ↑、冲突可解释",
        fs=6.8,
        color=GREY,
        ha="center",
    )
    save(fig, "fig04-review-cycle.png")


# ------------------------------------------------------------------ fig05
def fig05():
    fig, ax = new(9.2, 4.7, 100, 50)
    ax.add_patch(Rectangle((1, 1), 98, 48, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        47.2,
        "发布与消费契约：两条路径，同一套离线校验",
        fs=7.2,
        color="#666666",
    )

    box(ax, 3, 33, 30, 10, "", fc=BLUE_L, ec=BLUE)
    label(
        ax,
        18,
        40.6,
        "方式 A：固定 tag 本地构建",
        fs=8.0,
        color=BLUE,
        bold=True,
        ha="center",
    )
    label(
        ax,
        18,
        36.4,
        "git checkout $TAG → venv → release_pack",
        fs=6.3,
        color="#333333",
        ha="center",
    )

    box(ax, 3, 18, 30, 10, "", fc=BLUE_L, ec=BLUE)
    label(
        ax,
        18,
        25.6,
        "方式 B：下载 release 资产",
        fs=8.0,
        color=BLUE,
        bold=True,
        ha="center",
    )
    label(
        ax, 18, 21.4, "curl → tar -xzf → 校验契约", fs=6.3, color="#333333", ha="center"
    )

    box(ax, 39, 25, 26, 10, "", fc=ORANGE_L, ec=ORANGE)
    label(
        ax,
        52,
        32.4,
        "发布包 stage/ + tar.gz",
        fs=8.0,
        color=ORANGE,
        bold=True,
        ha="center",
    )
    label(
        ax,
        52,
        28.2,
        "domain_terms.txt · manifest.json · 替换规则",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 33.3, 37.5, 38.5, 31.5, color=GREY, lw=1.3)
    arrow(ax, 33.3, 23.0, 38.5, 28.0, color=GREY, lw=1.3)

    box(ax, 72, 25, 25, 10, "", fc=GREEN_L, ec=GREEN)
    label(ax, 84.5, 32.4, "下游离线门禁", fs=8.0, color=GREEN, bold=True, ha="center")
    label(
        ax,
        84.5,
        28.2,
        "verify_release_contract：\nsha256 · 计数 · 版本一致性",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 65.3, 30.0, 71.5, 30.0, color=GREEN, lw=1.5)

    box(ax, 39, 8, 58, 10, "", fc="#ffffff", ec=GREY)
    label(
        ax,
        68,
        14.6,
        "运行期只读本地文件：不联网、不重算、不依赖时序数据",
        fs=7.2,
        color=GREY,
        bold=True,
        ha="center",
    )
    label(
        ax,
        68,
        10.4,
        "集成期可跑 Python 与拉取资产；运行期只做文件校验 —— 环境隔离决定可复现性",
        fs=6.3,
        color="#333333",
        ha="center",
    )
    arrow(ax, 84.5, 24.6, 68, 18.6, color=GREY, lw=1.0, ls="--")
    save(fig, "fig05-release-contract.png")


# ------------------------------------------------------------------ fig06
def fig06():
    fig, ax = new(9.2, 5.2, 100, 56)
    ax.add_patch(Rectangle((1, 1), 98, 54, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        53.1,
        "Rime / fcitx 安全导入：先备份、再写入、失败必回滚",
        fs=7.2,
        color="#666666",
    )

    ys = [44.0, 35.0, 26.0, 17.0]
    steps = [
        ("① 生成导入文件", "pipeline.rime_export → .rime_import_<dict>.txt"),
        (
            "② 备份用户词库",
            "backup_paths: ~/.local/share/fcitx5/rime、~/.config/fcitx5/rime",
        ),
        ("③ 写入用户词库", "检测 userdb 锁；写入 *.userdb 或词典目录"),
        ("④ 校验词条与冲突", "计数比对 + 失败即进入回滚分支"),
    ]
    for y, (t1, t2) in zip(ys, steps, strict=False):
        box(ax, 8, y, 52, 7.4, "", fc=BLUE_L, ec=BLUE)
        label(ax, 10, y + 5.0, t1, fs=8.0, color=BLUE, bold=True)
        label(ax, 10, y + 2.2, t2, fs=6.4, color="#333333")
    for y in [44.0, 35.0, 26.0]:
        arrow(ax, 34, y - 0.2, 34, y - 2.2, color=BLUE, lw=1.6)

    box(ax, 68, 26.0, 24, 7.4, "", fc=GREEN_L, ec=GREEN)
    label(
        ax, 80, 31.0, "⑤ 可选重启 fcitx5", fs=8.0, color=GREEN, bold=True, ha="center"
    )
    label(ax, 80, 28.2, "--no-restart 时不重启", fs=6.4, color="#333333", ha="center")
    arrow(ax, 61.2, 21.6, 67.5, 28.6, color=GREEN, lw=1.5)

    box(ax, 68, 14.0, 24, 8.4, "", fc=RED_L, ec=RED)
    label(ax, 80, 19.6, "回滚：还原备份", fs=8.0, color=RED, bold=True, ha="center")
    label(
        ax,
        80,
        16.4,
        "以备份清单为准，逐文件覆盖回原路径",
        fs=6.2,
        color="#333333",
        ha="center",
    )
    arrow(ax, 61, 22.0, 67.5, 19.5, color=RED, lw=1.2, ls="--")
    label(ax, 61.5, 24.4, "失败", fs=6.6, color=RED)

    label(
        ax,
        8,
        11.0,
        "边界：仓库是唯一事实源；artifacts/.rime_import_*.txt、rime_backups/、*.userdb 属本机状态，不入库。",
        fs=7.0,
        color=RED,
        bold=True,
    )
    label(
        ax,
        8,
        6.4,
        "无桌面环境（CI/容器）时：只产出导入文件，不执行③~⑤；userdb 锁与 DBus 缺失都会让写入失败，属预期失败而非缺陷。",
        fs=6.9,
        color=GREY,
    )
    save(fig, "fig06-rime-import.png")


# ------------------------------------------------------------------ fig07
def fig07():
    fig, ax = new(9.2, 5.0, 100, 54)
    ax.add_patch(Rectangle((1, 1), 98, 52, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        51.0,
        "17 个 pipeline 可执行模块 + 15 个 scripts（括号内为源码行数）",
        fs=7.2,
        color="#666666",
    )

    groups = [
        (
            "提取与语料",
            BLUE,
            ["extract_candidates (1440)", "review_pack (379)", "apply_decisions (402)"],
            44.0,
        ),
        (
            "构建与词表",
            ORANGE,
            ["build_terms (317)", "proper_names (269)", "ime_acceptance_pack (405)"],
            30.0,
        ),
        (
            "导出",
            GREEN,
            [
                "export_registry (713)",
                "generate_dict_yaml (226)",
                "generate_manifest (371)",
            ],
            16.0,
        ),
        (
            "IME 集成",
            "#7a4b8c",
            ["rime_export (242)", "rime_import_safe (613)", "sync_to_fcitx (87)"],
            44.0,
        ),
        (
            "发布与门禁",
            "#8a6a00",
            [
                "release_pack (424)",
                "verify_release_contract (264)",
                "validate_registry (424)",
            ],
            30.0,
        ),
        (
            "公共与脚本",
            GREY,
            [
                "common (303)",
                "scripts/ 15 个：GB/T·IAEA·ITER·OCR",
                "差异审校与 registry 审计",
            ],
            16.0,
        ),
    ]
    xs = [3.0, 36.0, 69.0]
    for i, (gname, c, items, _) in enumerate(groups):
        col = i % 3
        row = i // 3
        x = xs[col]
        yy = 40.0 - row * 14.0
        box(ax, x, yy, 29, 11.4, "", fc="#ffffff", ec=c, lw=1.3)
        label(ax, x + 1.2, yy + 9.6, gname, fs=8.0, color=c, bold=True)
        for j, it in enumerate(items):
            label(ax, x + 1.2, yy + 6.6 - j * 3.0, "· " + it, fs=6.4, color="#333333")
    save(fig, "fig07-cli-map.png")


# ------------------------------------------------------------------ fig08
def fig08():
    fig, ax = new(9.2, 4.9, 100, 52)
    ax.add_patch(Rectangle((1, 1), 98, 50, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        49.1,
        "质量阶梯：右侧越高越晚拦，左侧越低越便宜",
        fs=7.2,
        color="#666666",
    )

    steps = [
        ("① 严格 UTF-8 编码门", "读 terms/ 即快速失败", 8, GREEN_L, GREEN),
        ("② validate_registry", "四表 schema/引用/唯一性", 17, GREEN_L, GREEN),
        ("③ pytest（211 passed 基线）", "行为回归", 26, BLUE_L, BLUE),
        ("④ pre-commit 钩子", "提交前拦：validate + pytest", 35, BLUE_L, BLUE),
        (
            "⑤ 发布契约校验",
            "release_pack → verify_release_contract",
            44,
            ORANGE_L,
            ORANGE,
        ),
        ("⑥ manifest 校验", "sha256 + 计数 + 版本一致", 53, ORANGE_L, ORANGE),
    ]
    for i, (t, sub, y, fc, ec) in enumerate(steps):
        box(ax, 3 + i * 0.0, y, 46, 7.2, "", fc=fc, ec=ec)
        label(ax, 5, y + 4.6, t, fs=7.8, color=ec, bold=True)
        label(ax, 5, y + 2.0, sub, fs=6.4, color="#333333")
    for i in range(len(steps) - 1):
        arrow(ax, 25, steps[i][2] + 7.4, 25, steps[i + 1][2] - 0.4, color=GREY, lw=1.2)

    box(ax, 54, 24, 43, 20, "", fc="#ffffff", ec=GREY, lw=0.9)
    label(ax, 56, 41.0, "每一级的失败长什么样", fs=7.8, color=GREY, bold=True)
    fails = [
        "① 坏字节 → 直接抛错，不写任何产物",
        "② 重复 concept_id → 报行号与冲突项",
        "③ 断言失败 → 用哪个 fixture 说话",
        "④ 提交被拒 → 需先修 registry 再 commit",
        "⑤ 缺文件/计数不符 → 打印差异清单",
        "⑥ sha256 不符 → 拒绝加载该发布包",
    ]
    for j, f in enumerate(fails):
        label(ax, 56, 37.6 - j * 3.0, f, fs=6.3, color="#333333")
    label(
        ax,
        54,
        18.0,
        "原则：低层便宜、高层昂贵；同一缺陷尽量在最低层拦住。",
        fs=7.0,
        color=RED,
        bold=True,
    )
    save(fig, "fig08-qa-ladder.png")


# ------------------------------------------------------------------ fig09
def fig09():
    """Registry 四表规模（数据源：pipeline.validate_registry 2026-11-18 实测）"""
    fig, ax = new(9.2, 3.9, 100, 42)
    ax.add_patch(Rectangle((1, 1), 98, 40, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        38.9,
        "Registry 四表规模与派生比值（validate_registry 实测，2026-11-18）",
        fs=7.2,
        color="#666666",
    )
    data = [
        ("aliases.tsv 别名边", 10251, "#2f6fa8"),
        ("definitions.tsv 定义", 6150, "#8a6a00"),
        ("concepts.tsv 概念节点", 3075, BLUE),
        ("evidence.tsv 证据边", 3202, GREEN),
    ]
    for i, (name, v, c) in enumerate(data):
        y = 27.0 - i * 6.2
        ax.add_patch(
            Rectangle(
                (26, y), v / 10251 * 56, 4.2, facecolor=c, alpha=0.85, edgecolor=c
            )
        )
        label(ax, 3, y + 2.1, name, fs=7.6, color="#333333")
        label(
            ax, 26 + v / 10251 * 56 + 1.0, y + 2.1, f"{v:,}", fs=7.6, color=c, bold=True
        )
    label(
        ax,
        26,
        5.0,
        "派生比值：别名/概念 = 10251/3075 = 3.33 ；定义/概念 = 6150/3075 = 2.00 ；证据/概念 = 3202/3075 = 1.04",
        fs=6.9,
        color=GREY,
    )
    save(fig, "fig09-registry-scale.png")


# ------------------------------------------------------------------ fig10
def fig10():
    """词表构成与构建期调整（数据源：artifacts/domain_terms_build_stats.json）"""
    fig, ax = new(9.2, 3.9, 100, 42)
    ax.add_patch(Rectangle((1, 1), 98, 40, fill=False, ec="#cccccc", lw=0.8))
    label(
        ax,
        2.5,
        38.9,
        "最终词表构成与构建期调整（build_stats.json，v2026.11.08 产物）",
        fs=7.2,
        color="#666666",
    )

    # 堆叠条：total 6530 = zh 3904 + en 2626
    ax.add_patch(
        Rectangle(
            (6, 24), 3904 / 6530 * 88, 7.0, facecolor="#2f6fa8", edgecolor="#2f6fa8"
        )
    )
    ax.add_patch(
        Rectangle(
            (6 + 3904 / 6530 * 88, 24),
            2626 / 6530 * 88,
            7.0,
            facecolor="#b4611a",
            edgecolor="#b4611a",
        )
    )
    label(
        ax,
        6 + 3904 / 6530 * 88 / 2,
        27.5,
        "中文词 3904",
        fs=8.0,
        color="white",
        bold=True,
        ha="center",
    )
    label(
        ax,
        6 + 3904 / 6530 * 88 + 2626 / 6530 * 88 / 2,
        27.5,
        "英文词 2626",
        fs=8.0,
        color="white",
        bold=True,
        ha="center",
    )
    label(ax, 6, 22.0, "总计 6530 条（domain_terms.txt）", fs=7.4, color=GREY)

    adj = [
        ("新增 added", 156, GREEN),
        ("移除 removed", 1, RED),
        ("同义归并 synonyms_mapped", 5, ORANGE),
        ("专名排除 proper_name_excluded", 3, "#7a4b8c"),
    ]
    for i, (n, v, c) in enumerate(adj):
        y = 16.0 - i * 3.4
        ax.add_patch(
            Rectangle(
                (6, y), max(v / 156 * 60, 0.6), 2.2, facecolor=c, alpha=0.9, edgecolor=c
            )
        )
        label(ax, 3, y + 1.1, n, fs=6.9, color="#333333")
        label(
            ax,
            6 + max(v / 156 * 60, 0.6) + 0.8,
            y + 1.1,
            str(v),
            fs=7.0,
            color=c,
            bold=True,
        )
    label(ax, 60, 15.0, "构建期调整相对总量很小（<2.5%）", fs=7.0, color=GREY)
    label(ax, 60, 11.6, "词表规模主要由 Registry 规模决定，", fs=7.0, color=GREY)
    label(ax, 60, 9.0, "而非提取轮次", fs=7.0, color=GREY)
    save(fig, "fig10-build-funnel.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for fn in (fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09, fig10):
        fn()
    print("done")
