from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from pipeline.term_lint import BadTerm, lint_text, load_registry, load_scope_exceptions

REPO_ROOT = Path(__file__).resolve().parents[1]


def _bad(term: str, kind: str = "forbidden") -> BadTerm:
    return BadTerm(
        term=term,
        kind=kind,
        suggestion="X",
        concept_id="c",
        source="terms/registry/aliases.tsv:1",
        lang="zh",
    )


def test_scope_exceptions_file_loads_real_terms() -> None:
    exc = load_scope_exceptions(REPO_ROOT)
    assert "封闭磁面" in exc["封闭"]
    assert "热流密度" in exc["热流"]
    assert "中性束注入器" in exc["中性束注入"]
    assert "核燃料芯块" in exc["燃料芯块"]


def test_allow_context_exempts_compound_and_standalone_stays_strict() -> None:
    exc = {"封闭": ["封闭磁面"]}
    text = "靠近最后一个封闭磁面。\n这是封闭实验。\n"
    got = lint_text(
        text,
        bad=[_bad("封闭")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
        scope_exceptions=exc,
    )
    # Only the second sentence is reported; the first is a registered context.
    assert len(got) == 1
    assert got[0]["line"] == 2
    assert got[0]["scope_decision"] == "review"


def test_standalone_bad_term_is_strict_error() -> None:
    got = lint_text(
        "端口插件在这里。\n",
        bad=[_bad("端口插件")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
    )
    assert len(got) == 1
    assert got[0]["scope_decision"] == "strict"
    assert got[0]["severity"] == "error"


def test_unknown_compound_is_review_warning() -> None:
    got = lint_text(
        "这是中性束注入器阵列。\n",
        bad=[_bad("中性束注入", "deprecated")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
    )
    assert len(got) == 1
    assert got[0]["scope_decision"] == "review"
    assert got[0]["severity"] == "warning"


def test_context_scope_can_be_disabled_for_legacy_behavior() -> None:
    got = lint_text(
        "这是中性束注入器阵列。\n",
        bad=[_bad("中性束注入", "deprecated")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
        context_scope=False,
    )
    assert got[0]["scope_decision"] == "strict"


def test_real_corpus_nbtf_injector_is_not_strict() -> None:
    reg = load_registry(REPO_ROOT)
    lines = (
        (REPO_ROOT / "terms/registry/definitions.tsv")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    row = next(line for line in lines if line.startswith("nbtf\tzh\t"))
    text = row.split("\t")[2]
    got = lint_text(
        text,
        bad=reg.bad,
        protected=reg.protected,
        file="definitions.tsv",
        audience="internal",
        profile=None,
        scope_exceptions=reg.scope_exceptions,
    )
    hits = [f for f in got if f["term"] == "中性束注入"]
    # The process use was normalized to 中性粒子束注入; the device phrase
    # 中性束注入器 stays in the text and is covered by its allow-context.
    assert "中性束注入器" in text
    assert hits == []


def test_audit_cli_reports_strict_and_review(tmp_path: Path) -> None:
    definitions = tmp_path / "definitions.tsv"
    definitions.write_text(
        "pedestal-physics\tzh\t输运屏障。\tcorpus\n", encoding="utf-8"
    )
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/audit_definition_terms.py",
            "--root",
            str(tmp_path),
            "--registry-dir",
            str(REPO_ROOT / "terms" / "registry"),
            "--definitions",
            str(definitions),
            "--format",
            "json",
            "--decision",
            "strict",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["contract"] == "fusion-definition-term-audit/v1"
    assert data["summary"]["strict"] == data["summary"]["findings"] == 1
    assert all(f["scope_decision"] == "strict" for f in data["findings"])
    assert all(f["line"] == f["definition_line"] for f in data["findings"])


def test_negated_exemption_goes_to_review() -> None:
    got = lint_text(
        "不封闭磁面存在。\n",
        bad=[_bad("封闭")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
        scope_exceptions={"封闭": ["封闭磁面"]},
    )
    assert len(got) == 1
    assert got[0]["scope_decision"] == "review"


def test_negated_context_does_not_shield_an_earlier_hit() -> None:
    # The prefix check must not disable the exemption for an unrelated hit.
    got = lint_text(
        "这是封闭实验，不封闭磁面存在。\n",
        bad=[_bad("封闭")],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
        scope_exceptions={"封闭": ["封闭磁面"]},
    )
    assert len(got) == 2
    assert [f["column"] for f in got] == [3, 9]
    assert all(f["scope_decision"] == "review" for f in got)


def test_audit_gate_counts_strict_even_when_filtered_out(tmp_path: Path) -> None:
    definitions = tmp_path / "definitions.tsv"
    definitions.write_text(
        "pedestal-physics\tzh\t输运屏障。\tcorpus\n"
        "radiated-power\tzh\t同步辐射与同步加速器辐射共同出现。\tcorpus\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/audit_definition_terms.py",
            "--root",
            str(tmp_path),
            "--registry-dir",
            str(REPO_ROOT / "terms" / "registry"),
            "--definitions",
            str(definitions),
            "--format",
            "json",
            "--decision",
            "review",
            "--fail-on-strict",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 1, proc.stderr
    data = json.loads(proc.stdout)
    assert data["summary"]["strict"] > 0
    assert data["summary"]["strict_total"] == data["summary"]["strict"]
    assert data["summary"]["review"] == data["summary"]["findings"]


def test_audit_rejects_empty_or_malformed_input(tmp_path: Path) -> None:
    empty = tmp_path / "empty.tsv"
    empty.write_text("", encoding="utf-8")
    malformed = tmp_path / "bad.tsv"
    malformed.write_text("bad\tonly-two-fields\n", encoding="utf-8")
    for path in (empty, malformed):
        proc = subprocess.run(
            [
                sys.executable,
                "scripts/audit_definition_terms.py",
                "--definitions",
                str(path),
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 2, (path, proc.stdout, proc.stderr)
        assert "audit_definition_terms:" in proc.stderr


def test_curated_contexts_exempt_real_valid_uses() -> None:
    reg = load_registry(REPO_ROOT)
    samples = {
        "回收": "永久处置废物是不可回收、需要地质处置的活化材料。",
        "大半径": "环形等离子体的大半径与小半径之比。",
        "错位": "该地质断层显示出具有重复性过去运动或多次运动（显著变形和/或错位）的证据。",
        "监管批准": "在监管批准下被授权方之间的放射性物质转移。",
        "质子": "等概率地生成氦核/中子、氚/质子的同时释放能量。",
        "辅助功率": "它使加热等离子体至受控点火值所需的辅助功率最小。",
        "燃料芯块": "包壳用于容纳核燃料芯块并包容裂变产物。",
        "扰动": "聚变堆主要参数在远大于 α 粒子慢化时间或磁扰动穿透等离子体的时间或机械结构热平衡的时间内保持不变的运行。",
        "热流": "与现有装置在边缘局域模间歇期附着高约束模条件下的刮削层热流宽度测量相符。",
        "间隙": "放电期间主动控制等离子体与器壁间隙以保持形状的方法。",
        "穿透": "电流穿透优于偶宇称。",
        "供电": "经逆变器由厂内蓄电池供电的母线。",
        "封闭": "围绕被测电流形成封闭的环。",
        "碰撞频率": "输运系数与碰撞频率无关。",
        "腐蚀": "腐蚀释放的金属离子在冷却剂回路中被中子通量活化后产生的放射性核素。",
        "转化": "通过电荷交换将加速离子转化为中性粒子。",
        "流量": "温度或流体流量的变化。",
        "热通量": "热通量工程分析工具包（Heat flux Engineering Analysis Toolkit）。",
        "最佳": "以实现对测量和/或观测数据的最佳拟合的过程。",
        "步骤": "采样可作为测量的预备步骤。",
        "喷射": "向火源喷射水。",
        "波加热": "主要包括中性粒子束注入和射频波加热等。",
        "弯曲": "带受控摩擦的弯曲导管。",
        "覆盖层": "在工程覆盖层之下。",
    }
    for term, text in samples.items():
        hits = [
            h
            for h in lint_text(
                text,
                bad=reg.bad,
                protected=reg.protected,
                file="x.md",
                audience="internal",
                profile=None,
                scope_exceptions=reg.scope_exceptions,
            )
            if h["term"] == term
        ]
        assert hits == [], (term, hits)


def test_pending_strict_items_are_exact() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/audit_definition_terms.py",
            "--format",
            "json",
            "--decision",
            "strict",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    pending = {(f["concept_id"], f["term"]) for f in data["findings"]}
    assert pending == set()
    assert data["summary"]["strict"] == 0


def test_ascii_allowed_context_matching_is_case_insensitive() -> None:
    got = lint_text(
        "Dimensionless group for LIQUID-METAL MHD PRESSURE DROP in the blanket.\n",
        bad=[
            BadTerm(
                term="mhd pressure drop",
                kind="forbidden",
                suggestion="MHD压降",
                lang="en",
            )
        ],
        protected=set(),
        file="x.md",
        audience="internal",
        profile=None,
        scope_exceptions={"mhd pressure drop": ["liquid-metal MHD pressure drop"]},
    )
    assert got == []
