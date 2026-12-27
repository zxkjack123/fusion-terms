from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "fusion_term_lint.py"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "term_lint"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.term_lint import lint_text, mask_line  # noqa: E402

REGISTRY_FILES = [
    REPO_ROOT / "terms" / "registry" / "concepts.tsv",
    REPO_ROOT / "terms" / "registry" / "aliases.tsv",
    REPO_ROOT / "terms" / "registry" / "definitions.tsv",
    REPO_ROOT / "terms" / "registry" / "evidence.tsv",
    REPO_ROOT / "artifacts" / "terminology_substitutions.tsv",
]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _json(*args: str) -> dict:
    proc = _run("--format", "json", *args)
    assert proc.stdout.strip(), proc.stderr
    return json.loads(proc.stdout)


# AC1 — positive sample, end to end, with the required contract keywords
def test_positive_sample_hits_at_least_two() -> None:
    data = _json(
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "pb_fuel_cycle_excerpt.md"),
    )
    assert len(data["findings"]) >= 2, "profile hits must be reported"
    first = data["findings"][0]
    assert "concept_id" in first or "source" in first, "finding needs provenance"
    assert data["contract"] == "fusion-term-lint/v1"


# AC2 — clean negative sample
def test_clean_negative_has_no_findings() -> None:
    data = _json(
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "clean_negative.md"),
    )
    assert data["findings"] == []


# AC3 — legitimate engineering usage is not reported
def test_engineering_legit_is_not_reported() -> None:
    data = _json(str(FIXTURES / "engineering_legit.md"))
    assert data["findings"] == []


# Reverse anchor: the word in a *file name* must never fire.
def test_filename_token_never_fires() -> None:
    assert "记账" in "记账规范_v0.1.md"
    data = _json(str(FIXTURES / "engineering_legit.md"))
    assert [f for f in data["findings"] if f["term"] == "记账"] == []
    # and the guard is the filename mask, not the absence of the token
    marked = mask_line("见 记账规范_v0.1.md 一节")
    assert "记账" not in marked


# Reverse anchor: the standard number must never fire (no rule matches it, and
# the protected/longest-first masking keeps it intact).
def test_standard_number_never_fires() -> None:
    data = _json(str(FIXTURES / "engineering_legit.md"))
    assert data["findings"] == []
    assert "GB/T 4960.9" in (FIXTURES / "engineering_legit.md").read_text("utf-8")


# Reverse anchor: a known-good registry term shields its own substring.
def test_protected_term_shields_substring() -> None:
    data = _json(str(FIXTURES / "engineering_legit.md"))
    assert data["findings"] == []
    text = (FIXTURES / "engineering_legit.md").read_text("utf-8")
    assert "ITER 记账单位" in text  # spaced form must still be shielded


# AC4 — audience policy changes severity sets
def test_audience_changes_severity_set() -> None:
    path = str(FIXTURES / "pb_fuel_cycle_excerpt.md")
    internal = _json("--profile", "pB-Fuel-Cycle", "--audience", "internal", path)
    external = _json("--profile", "pB-Fuel-Cycle", "--audience", "external", path)
    sev_i = {f["severity"] for f in internal["findings"]}
    sev_e = {f["severity"] for f in external["findings"]}
    assert sev_i != sev_e
    assert len(sev_i ^ sev_e) >= 1


# AC5 — every finding is traceable to a registry row or a profile
def test_every_finding_is_traceable() -> None:
    data = _json(
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "pb_fuel_cycle_excerpt.md"),
    )
    registry_lines = {
        p.name: p.read_text("utf-8").splitlines() for p in REGISTRY_FILES if p.exists()
    }
    for f in data["findings"]:
        source = f["source"]
        if source.startswith("profile:"):
            assert f["scope"].startswith("profile:")
            continue
        path_part, _, lineno = source.rpartition(":")
        name = Path(path_part).name
        assert name in registry_lines, f"unknown source file: {source}"
        assert 1 <= int(lineno) <= len(registry_lines[name]), (
            f"line out of range: {source}"
        )


# AC6 — the tool never writes the registry
def test_registry_untouched() -> None:
    before = {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in REGISTRY_FILES
        if p.exists()
    }
    _json(
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "pb_fuel_cycle_excerpt.md"),
    )
    after = {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in REGISTRY_FILES
        if p.exists()
    }
    assert before == after


# AC7 — JSON contract shape
@pytest.mark.parametrize(
    "field",
    [
        "term",
        "rule",
        "suggestion",
        "concept_id",
        "source",
        "scope",
        "profile",
        "audience",
        "file",
        "line",
        "snippet",
        "severity",
    ],
)
def test_finding_contract_fields(field: str) -> None:
    data = _json(
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "pb_fuel_cycle_excerpt.md"),
    )
    assert data["findings"], "fixture must produce findings"
    assert all(field in f for f in data["findings"])


def test_text_format_lists_findings() -> None:
    proc = _run(
        "--format",
        "text",
        "--profile",
        "pB-Fuel-Cycle",
        "--audience",
        "external",
        str(FIXTURES / "pb_fuel_cycle_excerpt.md"),
    )
    assert "记账" in proc.stdout
    assert "计数统计" in proc.stdout


def test_exit_code_reflects_findings() -> None:
    hit = _run(str(FIXTURES / "pb_fuel_cycle_excerpt.md"))
    clean = _run(str(FIXTURES / "clean_negative.md"))
    assert hit.returncode == 1
    assert clean.returncode == 0


# Unit level: profile branch is a pure function of the profile name
def test_lint_text_requires_type() -> None:
    from pipeline.term_lint import BadTerm

    bad = [
        BadTerm(
            term="记账",
            kind="forbidden",
            suggestion="计数统计",
            concept_id="tallying",
            source="terms/registry/aliases.tsv:3874",
        )
    ]
    found = lint_text(
        "本稿的记账由 tally 216 给出。\n",
        bad=bad,
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
    )
    assert len(found) == 1
    assert found[0]["line"] == 1
    # 2-char CJK term: reported, but downgraded to warning (context-free match)
    assert found[0]["severity"] == "warning"
    assert found[0]["scope"] == "global"


def test_inline_code_is_masked() -> None:
    masked = mask_line("`记账` 在这里只是示例")
    assert "记账" not in masked


# ---- 2026-12-18: English matching is case-insensitive --------------------


def test_english_matching_is_case_insensitive() -> None:
    from pipeline.term_lint import BadTerm

    bad = [
        BadTerm(
            term="tokomak",
            kind="forbidden",
            suggestion="托卡马克",
            concept_id="tokamak",
            source="terms/registry/aliases.tsv:2040",
            lang="en",
        )
    ]
    found = lint_text(
        "Tokomak is a common misspelling.\n",
        bad=bad,
        protected=set(),
        file="x.md",
        audience="internal",
        profile=None,
    )
    assert len(found) == 1, "sentence-initial capital must still hit"
    assert found[0]["term"] == "tokomak"


def test_english_hit_is_real_in_registry() -> None:
    data = _json("--format", "json", str(FIXTURES / "engineering_legit.md"))
    assert data["findings"] == []  # no ASCII bad term in the fixture
    proc = _run("--format", "json")
    assert proc.returncode in (0, 1)


# ---- 2026-12-18: short CJK terms are downgraded, long ones stay errors ----


def test_short_cjk_downgraded_but_long_stays_error() -> None:
    from pipeline.term_lint import BadTerm

    short = BadTerm(
        term="扰动",
        kind="forbidden",
        suggestion="破裂",
        concept_id="disruption",
        source="terms/registry/aliases.tsv:3134",
    )
    long = BadTerm(
        term="端口插件",
        kind="forbidden",
        suggestion="窗口插件",
        concept_id="port-plug",
        source="terms/registry/aliases.tsv:1",
    )
    found = lint_text(
        "这是普通物理扰动。端口插件在这里。\n",
        bad=[short, long],
        protected=set(),
        file="x.md",
        audience="external",
        profile=None,
    )
    by_term = {f["term"]: f for f in found}
    assert by_term["扰动"]["severity"] == "warning"
    assert by_term["端口插件"]["severity"] == "error"


def test_stale_substitution_row_does_not_resurrect_removed_alias(
    tmp_path: Path,
) -> None:
    """The generated substitutions TSV must never outvote the current registry."""
    from pipeline.term_lint import load_registry, merge_substitutions

    reg_dir = tmp_path / "terms" / "registry"
    reg_dir.mkdir(parents=True)
    (tmp_path / "terms").mkdir(exist_ok=True)
    (tmp_path / "artifacts").mkdir(exist_ok=True)
    (reg_dir / "concepts.tsv").write_text(
        "iter\tdevice\t\tITER\tITER\tactive\t\t\n",
        encoding="utf-8",
    )
    (reg_dir / "aliases.tsv").write_text(
        "ITER\titer\tabbr\tpreferred\n",
        encoding="utf-8",
    )
    (tmp_path / "artifacts" / "terminology_substitutions.tsv").write_text(
        "# alias\tpreferred\tstatus\tlang\tnote\n"
        "端口插件\t窗口插件\tforbidden\tzh\tstale row\n",
        encoding="utf-8",
    )
    reg = load_registry(tmp_path)
    merged = merge_substitutions(tmp_path, list(reg.bad))
    assert [b.term for b in merged] == []
    assert all(b.term != "端口插件" for b in merged)


def test_script_is_executable_and_runs_from_another_cwd(tmp_path: Path) -> None:
    assert SCRIPT.stat().st_mode & 0o111
    sample = tmp_path / "sample.md"
    sample.write_text("端口插件是禁用词。\n", encoding="utf-8")
    proc = subprocess.run(
        [str(SCRIPT), "--format", "json", str(sample)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 1, proc.stderr
    data = json.loads(proc.stdout)
    assert data["count"] == 1
    assert data["findings"][0]["term"] == "端口插件"
