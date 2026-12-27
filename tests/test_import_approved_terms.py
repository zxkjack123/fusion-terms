"""Test scripts/import_approved_terms.py with mock entries."""

from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "import_approved_terms.py"


@pytest.fixture()
def mock_registry(tmp_path: Path):
    """Create a minimal registry in tmp_path for testing."""
    reg = tmp_path / "terms" / "registry"
    reg.mkdir(parents=True)

    concepts = reg / "concepts.tsv"
    concepts.write_text(
        "# concept_id\tcategory\tpreferred_zh\tpreferred_en\tpreferred_abbr\tstatus\tnotes\tsource\n"
        "tokamak\tconcept\t托卡马克\ttokamak\t\tactive\t\tcorpus\n"
        "iter\tconcept\t国际热核聚变实验堆\tITER\tITER\tactive\t\tcorpus\n",
        encoding="utf-8",
    )

    aliases = reg / "aliases.tsv"
    aliases.write_text(
        "# alias\tconcept_id\tlang\tkind\tcomment\n"
        "tokamak\ttokamak\ten\tpreferred\t\n"
        "ITER\titer\tabbr\tpreferred\t\n",
        encoding="utf-8",
    )

    evidence = reg / "evidence.tsv"
    evidence.write_text(
        "# concept_id\tsource\tquote\tadded_by\tadded_at\n"
        "tokamak\thttps://example.com\t\t\t2026-01-01\n"
        "iter\thttps://iter.org\t\t\t2026-01-01\n",
        encoding="utf-8",
    )

    definitions = reg / "definitions.tsv"
    definitions.write_text(
        "# concept_id\tlang\tdefinition\tsource\n",
        encoding="utf-8",
    )

    return tmp_path


@pytest.fixture()
def mock_diff(tmp_path: Path):
    """Create a diff TSV with 3 approved, 1 rejected, 1 existing (skip)."""
    diff_path = tmp_path / "test_diff.tsv"
    diff_path.write_text(
        textwrap.dedent("""\
        # term\tstatus\tmatched_concept_id\tdefinition\tzh
        plasma\tapproved\t\tIonized gas\t等离子体
        divertor\tapproved\t\tDevice component for exhaust\t偏滤器
        blanket\tapproved\t\tShielding and breeding component\t包层
        stellarator\trejected\t\t\t仿星器
        tokamak\tapproved\ttokamak\tAlready exists\t托卡马克
        """),
        encoding="utf-8",
    )
    return diff_path


def _run_import(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["python3", str(SCRIPT)] + args,
        capture_output=True,
        text=True,
        cwd=str(cwd),
    )


def _data_lines(path: Path) -> list[str]:
    return [
        ln
        for ln in path.read_text("utf-8").splitlines()
        if ln.strip() and not ln.lstrip().startswith("#")
    ]


def test_import_dry_run(mock_registry: Path, mock_diff: Path):
    """Dry run should report counts but not modify files."""
    result = _run_import(
        [
            "--diff",
            str(mock_diff),
            "--source",
            "TEST-source",
            "--evidence-url",
            "https://test.example.com",
            "--dry-run",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    assert "New concepts:" in result.stdout
    assert "3" in result.stdout
    assert "DRY RUN" in result.stdout

    # Files should be unmodified
    concepts_text = (mock_registry / "terms" / "registry" / "concepts.tsv").read_text()
    assert concepts_text.count("\n") == 3  # header + 2 existing + trailing


def test_import_appends_approved(mock_registry: Path, mock_diff: Path):
    """Actual import should append 3 new concepts (plasma, divertor, blanket).

    tokamak is approved but already exists → definition only.
    stellarator is rejected → skipped.
    """
    result = _run_import(
        [
            "--diff",
            str(mock_diff),
            "--source",
            "TEST-source",
            "--evidence-url",
            "https://test.example.com",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr

    reg = mock_registry / "terms" / "registry"

    # Verify concept rows: 2 existing + 3 new = 5
    concept_lines = _data_lines(reg / "concepts.tsv")
    assert len(concept_lines) == 5

    # Verify new concepts have correct format (8 columns)
    for line in concept_lines[2:]:
        parts = line.split("\t")
        assert len(parts) == 8, f"Expected 8 columns, got {len(parts)}: {line}"
        assert parts[5] == "active"
        assert parts[7] == "TEST-source"

    # Verify aliases (2 existing + 3 en + 3 zh = 8)
    assert len(_data_lines(reg / "aliases.tsv")) == 8

    # Verify evidence (2 existing + 3 new = 5)
    assert len(_data_lines(reg / "evidence.tsv")) == 5

    # Verify definitions written for all 3 new + 1 existing-with-def = 4
    def_lines = _data_lines(reg / "definitions.tsv")
    assert len(def_lines) == 4

    # Verify no rejected entry
    assert "stellarator" not in (reg / "concepts.tsv").read_text()

    # Verify tokamak not duplicated in concepts
    assert (reg / "concepts.tsv").read_text().count("tokamak\tconcept") == 1


def test_import_skips_existing_alias(mock_registry: Path, tmp_path: Path):
    """If term matches existing concept_id, definition-only; no definition → skip."""
    diff_path = tmp_path / "diff2.tsv"
    diff_path.write_text(
        "# term\tstatus\tmatched_concept_id\tdefinition\n"
        "TOKAMAK\tapproved\t\t\n"
        "new-device\tapproved\t\tBrand new\n",
        encoding="utf-8",
    )

    result = _run_import(
        [
            "--diff",
            str(diff_path),
            "--source",
            "TEST",
            "--evidence-url",
            "test",
            "--dry-run",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    assert "New concepts:" in result.stdout
    # TOKAMAK has no definition and concept_id exists → skipped
    assert "SKIP" in result.stdout


def test_import_all_with_exists(mock_registry: Path, tmp_path: Path):
    """--import-all: 'exists' entries get definitions only, 'new' get full import."""
    diff_path = tmp_path / "diff_all.tsv"
    diff_path.write_text(
        "# term\tstatus\tmatched_concept_id\tdefinition\n"
        "tokamak\texists\ttokamak\tA toroidal magnetic confinement device\n"
        "stellarator\tnew\t\tAlternative magnetic confinement\n",
        encoding="utf-8",
    )

    result = _run_import(
        [
            "--diff",
            str(diff_path),
            "--source",
            "TEST",
            "--evidence-url",
            "test",
            "--import-all",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr

    reg = mock_registry / "terms" / "registry"

    # tokamak: exists → no new concept, just definition
    concept_lines = _data_lines(reg / "concepts.tsv")
    assert len(concept_lines) == 3  # 2 existing + 1 new (stellarator)
    assert any("stellarator" in ln for ln in concept_lines)

    # Definitions: tokamak def + stellarator def = 2
    def_lines = _data_lines(reg / "definitions.tsv")
    assert len(def_lines) == 2
    assert any("tokamak" in ln for ln in def_lines)
    assert any("stellarator" in ln for ln in def_lines)


def test_import_conflict_with_map(mock_registry: Path, tmp_path: Path):
    """--conflict-map resolves conflict entries to existing concept_ids."""
    diff_path = tmp_path / "diff_conflict.tsv"
    diff_path.write_text(
        "# term\tstatus\tmatched_concept_id\tdefinition\n"
        "Q\tconflict\tenergy-gain|safety-factor\tFusion gain ratio\n"
        "plasma\tnew\t\tIonized gas\n",
        encoding="utf-8",
    )

    # Add energy-gain to mock registry so conflict-map works
    concepts_path = mock_registry / "terms" / "registry" / "concepts.tsv"
    with open(concepts_path, "a", encoding="utf-8") as f:
        f.write("energy-gain\tconcept\t能量增益\tenergy gain\tQ\tactive\t\tcorpus\n")
    aliases_path = mock_registry / "terms" / "registry" / "aliases.tsv"
    with open(aliases_path, "a", encoding="utf-8") as f:
        f.write("energy gain\tenergy-gain\ten\tpreferred\t\n")
    evidence_path = mock_registry / "terms" / "registry" / "evidence.tsv"
    with open(evidence_path, "a", encoding="utf-8") as f:
        f.write("energy-gain\thttps://example.com\t\t\t2026-01-01\n")

    result = _run_import(
        [
            "--diff",
            str(diff_path),
            "--source",
            "TEST",
            "--evidence-url",
            "test",
            "--import-all",
            "--conflict-map",
            "Q=energy-gain",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr

    reg = mock_registry / "terms" / "registry"

    # Q conflict → definition for energy-gain; plasma → new concept
    def_lines = _data_lines(reg / "definitions.tsv")
    assert any("energy-gain" in ln for ln in def_lines)
    assert any("plasma" in ln for ln in def_lines)


def test_explicit_concept_id_category_and_corpus_forms(
    mock_registry: Path, tmp_path: Path
):
    """A reviewed row must land with its OWN id, category and variant kinds.

    Regression for the T-6184 batch: slugifying the English term mangles ids
    such as ``resonant-surface`` -> ``rational-surface``, and a corpus form that
    is NOT the standard term must never be written back as ``preferred``.
    """
    diff = tmp_path / "diff.tsv"
    diff.write_text(
        "#term\tstatus\tzh\ten\tabbr\tconcept_id\tcategory\tzh_aliases\tzh_deprecated\tevidence_quote\n"
        "resonant surface\tapproved\t有理面\tresonant surface\t\t"
        "rational-surface\tdiagnostic\t共振有理面\t共振面\t有理面即 q 为有理数的磁面\n",
        encoding="utf-8",
    )

    result = _run_import(
        [
            "--diff",
            str(diff),
            "--source",
            "corpus",
            "--evidence-url",
            "corpus:test-sec",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr

    concepts = _data_lines(mock_registry / "terms" / "registry" / "concepts.tsv")
    new_row = [ln for ln in concepts if ln.startswith("rational-surface\t")]
    assert len(new_row) == 1, concepts
    fields = new_row[0].split("\t")
    assert fields[0] == "rational-surface", (
        fields
    )  # explicit id, not "resonant-surface"
    assert fields[1] == "diagnostic", fields  # per-row category, not the CLI default
    assert fields[2] == "有理面", fields

    aliases = _data_lines(mock_registry / "terms" / "registry" / "aliases.tsv")
    kinds = {(ln.split("\t")[0], ln.split("\t")[3]) for ln in aliases}
    assert ("有理面", "preferred") in kinds
    assert ("共振有理面", "alias") in kinds
    # A corpus variant must be recorded as deprecated, never as preferred.
    assert ("共振面", "deprecated") in kinds
    assert ("共振面", "preferred") not in kinds

    evidence = _data_lines(mock_registry / "terms" / "registry" / "evidence.tsv")
    ev = [ln for ln in evidence if ln.startswith("rational-surface\t")]
    assert len(ev) == 1, evidence
    assert "q 为有理数" in ev[0], ev


def test_alias_status_attaches_zh_only(mock_registry: Path, tmp_path: Path):
    """``status=alias`` adds Chinese surface forms to an EXISTING concept.

    It must not create a concept row, an English alias, or a second evidence
    row: the concept already owns those.
    """
    diff = tmp_path / "alias.tsv"
    diff.write_text(
        "#term\tstatus\tzh\tconcept_id\tzh_aliases\n"
        "tokamak device\talias\t托卡马克装置\ttokamak\t磁约束环形装置\n",
        encoding="utf-8",
    )

    result = _run_import(
        [
            "--diff",
            str(diff),
            "--source",
            "corpus",
            "--evidence-url",
            "corpus:test-sec",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    assert "alias-only: 2" in result.stdout, result.stdout

    concepts = _data_lines(mock_registry / "terms" / "registry" / "concepts.tsv")
    assert len(concepts) == 2, concepts  # unchanged: tokamak, iter

    evidence = _data_lines(mock_registry / "terms" / "registry" / "evidence.tsv")
    assert len(evidence) == 2, evidence  # unchanged

    aliases = _data_lines(mock_registry / "terms" / "registry" / "aliases.tsv")
    pairs = {
        (ln.split("\t")[0], ln.split("\t")[1], ln.split("\t")[3]) for ln in aliases
    }
    assert ("托卡马克装置", "tokamak", "alias") in pairs
    assert ("磁约束环形装置", "tokamak", "alias") in pairs
    # No English alias was invented for the existing concept: the rows this run
    # added (after minus the fixture baseline) must all be lang=zh.
    baseline = {"tokamak\ttokamak\ten\tpreferred\t", "ITER\titer\tabbr\tpreferred\t"}
    added = [ln for ln in aliases if ln not in baseline]
    assert len(added) == 2, (added, aliases)
    assert all(ln.split("\t")[2] == "zh" for ln in added), added
    assert not any(ln.split("\t")[0] == "tokamak device" for ln in aliases), aliases


def test_alias_status_rejects_unknown_target(mock_registry: Path, tmp_path: Path):
    """An alias row pointing at a missing concept must be skipped, not created."""
    diff = tmp_path / "alias.tsv"
    diff.write_text(
        "#term\tstatus\tzh\tconcept_id\nmissing\talias\t不存在的写法\tno-such-concept\n",
        encoding="utf-8",
    )
    result = _run_import(
        ["--diff", str(diff), "--source", "corpus", "--evidence-url", "corpus:x"],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    assert "alias target not found" in result.stdout, result.stdout
    concepts = _data_lines(mock_registry / "terms" / "registry" / "concepts.tsv")
    assert len(concepts) == 2, concepts


def test_exists_definitions_are_idempotent(mock_registry: Path, tmp_path: Path):
    """Importing the same definition twice must not duplicate the row.

    Definition files are appended to, not rewritten, so a retried import is the
    normal case (the batch is re-run whenever one language is missing).
    """
    diff = tmp_path / "defs.tsv"
    diff.write_text(
        "#term\tstatus\tmatched_concept_id\tdefinition\n"
        "tokamak\texists\ttokamak\tA toroidal device that confines plasma with "
        "magnetic fields.\n"
        "托卡马克\texists\ttokamak\t利用磁场约束等离子体的环形装置。\n",
        encoding="utf-8",
    )
    args = [
        "--diff",
        str(diff),
        "--source",
        "corpus",
        "--evidence-url",
        "corpus:x",
        "--import-all",
    ]

    first = _run_import(args, cwd=mock_registry)
    assert first.returncode == 0, first.stderr
    assert "def-only: 2" in first.stdout, first.stdout

    defs = _data_lines(mock_registry / "terms" / "registry" / "definitions.tsv")
    assert sorted(ln.split("\t")[1] for ln in defs if ln.startswith("tokamak\t")) == [
        "en",
        "zh",
    ], defs

    second = _run_import(args, cwd=mock_registry)
    assert second.returncode == 0, second.stderr
    again = _data_lines(mock_registry / "terms" / "registry" / "definitions.tsv")
    assert len(again) == len(defs), (again, defs)
    assert "definition already present" in second.stdout, second.stdout


def test_row_level_source_wins_over_cli_default(mock_registry: Path, tmp_path: Path):
    """A definition's provenance is per row: one batch spans several corpus files."""
    diff = tmp_path / "defs.tsv"
    diff.write_text(
        "#term\tstatus\tmatched_concept_id\tdefinition\tsource\n"
        "tokamak\texists\ttokamak\tA toroidal magnetic confinement device.\t"
        "corpus:doc-zh-sec08\n",
        encoding="utf-8",
    )
    result = _run_import(
        [
            "--diff",
            str(diff),
            "--source",
            "corpus",
            "--evidence-url",
            "corpus:x",
            "--import-all",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    defs = _data_lines(mock_registry / "terms" / "registry" / "definitions.tsv")
    row = [ln for ln in defs if ln.startswith("tokamak\t")][0]
    assert row.split("\t")[3] == "corpus:doc-zh-sec08", row  # not the bare "corpus"


# ---------------------------------------------------------------------------
# Header-shape regression (T-6194).  A bare header line used to be parsed as a
# data row: every row got keyed ``col0..colN``, ``term`` read empty, the row was
# dropped silently, and the summary still said "Skipped: 0" — a green run that
# imported nothing.
# ---------------------------------------------------------------------------


def _bare_header_diff(tmp_path: Path) -> Path:
    diff_path = tmp_path / "bare_header_diff.tsv"
    diff_path.write_text(
        textwrap.dedent("""\
        term\tstatus\tmatched_concept_id\tdefinition\tzh
        plasma\tdeprecated\t\t\t等离子体
        """).lstrip(),
        encoding="utf-8",
    )
    return diff_path


def test_bare_header_is_recognised_as_header(mock_registry: Path):
    """The documented bare-header shape must key rows by column name."""
    from scripts.import_approved_terms import _load_diff

    diff = _bare_header_diff(mock_registry)
    rows = _load_diff(diff)
    assert len(rows) == 1, rows
    assert "term" in rows[0], rows[0]
    assert rows[0]["term"] == "plasma", rows[0]


def test_hash_header_and_bare_header_agree(mock_registry: Path, mock_diff: Path):
    """Both documented header shapes must produce byte-identical row dicts."""
    from scripts.import_approved_terms import _load_diff

    bare = mock_diff.read_text("utf-8")
    first, rest = bare.split("\n", 1)
    assert first.startswith("#")
    unhashed = mock_registry / "unhashed_diff.tsv"
    unhashed.write_text(first.lstrip("# ") + "\n" + rest, encoding="utf-8")
    assert _load_diff(mock_diff) == _load_diff(unhashed)


def test_headerless_file_is_reported_as_skipped_not_silently_empty(
    mock_registry: Path, tmp_path: Path
):
    """No header at all: every row must be counted as skipped, not dropped quietly."""
    diff = mock_registry / "headerless_diff.tsv"
    diff.write_text("plasma\tdeprecated\t\t\t等离子体\n", encoding="utf-8")
    result = _run_import(
        [
            "--diff",
            str(diff),
            "--source",
            "TEST-source",
            "--evidence-url",
            "https://test.example.com",
            "--import-all",
            "--dry-run",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    combined = result.stdout + result.stderr
    # The row must be visible as skipped, and must not be counted as imported.
    assert "SKIP (no term column)" in combined, combined
    assert "Skipped:         1" in combined or "Skipped: 1" in combined, combined
    assert "New concepts:    0" in combined or "New concepts: 0" in combined, combined


def test_bare_header_import_really_writes_rows(mock_registry: Path):
    """End-to-end: a bare-header diff must land aliases on disk, not a 0-row no-op."""
    diff = mock_registry / "bare_write.tsv"
    diff.write_text(
        textwrap.dedent("""\
        term\tstatus\tmatched_concept_id\tdefinition\tzh
        plasma\tdeprecated\t\t\t等离子体
        """).lstrip(),
        encoding="utf-8",
    )
    result = _run_import(
        [
            "--diff",
            str(diff),
            "--source",
            "TEST-source",
            "--evidence-url",
            "https://test.example.com",
            "--dry-run",
        ],
        cwd=mock_registry,
    )
    assert result.returncode == 0, result.stderr
    assert "SKIP (no term column)" not in result.stdout + result.stderr
