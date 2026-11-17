from __future__ import annotations

import json
from pathlib import Path

from scripts.sample_gold import (
    ITEMS_HEADER,
    MANIFEST_HEADER,
    TARGETS,
    build_frame,
    main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_DIR = REPO_ROOT / "terms" / "registry"


def _read_tsv(path: Path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()]


def _write_truncated_fixture(root: Path) -> Path:
    """A registry too small to fill any main-set stratum."""
    registry = root / "registry"
    registry.mkdir(parents=True)
    (registry / "concepts.tsv").write_text(
        "# concept_id\tcategory\tpreferred_zh\tpreferred_en\tpreferred_abbr"
        "\tstatus\tnotes\tsource\n"
        "c1\tconcept\t甲\tc1en\t\tactive\tnotes\tcorpus\n"
        "c2\tconcept\t乙\tc2en\t\tactive\tnotes\tcorpus\n"
        "c3\tconcept\t丙\tc3en\t\tactive\tnotes\tIAEA-safety-glossary\n",
        encoding="utf-8",
    )
    (registry / "aliases.tsv").write_text(
        "# alias\tconcept_id\tlang\tkind\tcomment\n"
        "alias-one\tc1\ten\talias\tnote\n"
        "old-two\tc2\ten\tdeprecated\tnote\n"
        "σ-mixed\tc2\tmixed\talias\tnote\n",
        encoding="utf-8",
    )
    (registry / "evidence.tsv").write_text(
        "# concept_id\tsource\tquote\tadded_by\tadded_at\n"
        "c1\thttps://example.org/c1\t\t\t2026-01-01\n"
        "c2\thttps://example.org/c2\tquoted\t\t2026-01-01\n",
        encoding="utf-8",
    )
    return registry


def test_two_runs_are_byte_identical(tmp_path: Path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    assert main(["--out-dir", str(first), "--size", "pilot", "--seed", "20261105"]) == 0
    assert (
        main(["--out-dir", str(second), "--size", "pilot", "--seed", "20261105"]) == 0
    )

    assert (first / "items.tsv").read_bytes() == (second / "items.tsv").read_bytes()
    assert (first / "sampling_manifest.tsv").read_bytes() == (
        second / "sampling_manifest.tsv"
    ).read_bytes()
    assert (first / "sampling_report.json").read_bytes() == (
        second / "sampling_report.json"
    ).read_bytes()


def test_headers_are_exact(tmp_path: Path):
    out = tmp_path / "out"
    assert main(["--out-dir", str(out), "--size", "pilot", "--seed", "20261105"]) == 0

    items_lines = (out / "items.tsv").read_text(encoding="utf-8").splitlines()
    manifest_lines = (
        (out / "sampling_manifest.tsv").read_text(encoding="utf-8").splitlines()
    )
    assert items_lines[0] == "\t".join(ITEMS_HEADER)
    assert manifest_lines[0] == "\t".join(MANIFEST_HEADER)


def test_item_ids_are_unique_and_totals_match(tmp_path: Path):
    out = tmp_path / "out"
    assert main(["--out-dir", str(out), "--size", "main", "--seed", "20261105"]) == 0

    rows = _read_tsv(out / "items.tsv")[1:]
    item_ids = [row[0] for row in rows]
    assert len(item_ids) == len(set(item_ids))
    assert item_ids == sorted(item_ids)
    assert all(row[1] == "A_term_pair" for row in rows)
    assert all(row[7] == "" for row in rows)  # no definition payload for Unit A

    report = json.loads((out / "sampling_report.json").read_text(encoding="utf-8"))
    assert sum(report["achieved"].values()) == len(rows)
    assert sum(report["targets"].values()) == 400
    assert report["labels_present"] is False


def test_sha_of_items_and_manifest_agree(tmp_path: Path):
    out = tmp_path / "out"
    assert main(["--out-dir", str(out), "--size", "pilot", "--seed", "7"]) == 0

    items = _read_tsv(out / "items.tsv")[1:]
    manifest = _read_tsv(out / "sampling_manifest.tsv")[1:]
    hash_by_id = {row[0]: row[10] for row in items}
    stratum_by_id = {row[0]: row[9] for row in items}
    assert {row[0] for row in manifest} == set(hash_by_id)
    for row in manifest:
        item_id, stratum, source_table, row_hash, seed = row
        assert row_hash == hash_by_id[item_id]
        assert stratum == stratum_by_id[item_id]
        assert source_table in {"concepts.tsv", "aliases.tsv"}
        assert seed == "7"


def test_shortfall_on_truncated_fixture(tmp_path: Path):
    registry = _write_truncated_fixture(tmp_path)
    out = tmp_path / "out"

    assert (
        main(
            [
                "--out-dir",
                str(out),
                "--size",
                "main",
                "--seed",
                "20261105",
                "--registry-dir",
                str(registry),
            ]
        )
        == 0
    )

    report = json.loads((out / "sampling_report.json").read_text(encoding="utf-8"))
    # Candidate counts are far below the main-set targets.
    assert report["achieved"]["S2_corpus"] == 2
    assert report["achieved"]["S1_authoritative"] == 1
    assert report["achieved"]["S3_alias"] == 2  # alias-one + σ-mixed
    assert report["achieved"]["S4_deprecated"] == 1
    assert report["achieved"]["S5_forbidden"] == 0
    # c1 all-quote-empty concept + c2 mixed-language alias.
    assert report["achieved"]["S6_ambiguous"] == 2
    for stratum, target in TARGETS["main"].items():
        assert report["achieved"][stratum] <= target
        assert report["shortfall"][stratum] == target - report["achieved"][stratum]

    # Shortfall is recorded in the manifest as a trailing comment line.
    manifest_text = (out / "sampling_manifest.tsv").read_text(encoding="utf-8")
    assert "# shortfall\tS2_corpus\t98" in manifest_text
    assert manifest_text.splitlines()[0] == "\t".join(MANIFEST_HEADER)

    rows = _read_tsv(out / "items.tsv")[1:]
    assert len({row[0] for row in rows}) == len(rows)  # never duplicate to pad


def test_shortfall_free_real_pilot(tmp_path: Path):
    out = tmp_path / "out"
    assert main(["--out-dir", str(out), "--size", "pilot", "--seed", "20261105"]) == 0
    report = json.loads((out / "sampling_report.json").read_text(encoding="utf-8"))
    assert report["shortfall"] == dict.fromkeys(TARGETS["pilot"], 0)
    assert report["input_sha256"]
    assert report["labels_present"] is False
    # No shortfall => no comment lines in the manifest.
    manifest_text = (out / "sampling_manifest.tsv").read_text(encoding="utf-8")
    assert "# shortfall" not in manifest_text


def test_build_frame_is_pure(tmp_path: Path):
    registry = _write_truncated_fixture(tmp_path)
    items, manifest, report = build_frame(registry, "pilot", 20261105)
    assert len(items) == len(manifest)
    assert report["seed"] == 20261105
    assert report["size"] == "pilot"
    assert report["labels_present"] is False
    assert report["targets"] == TARGETS["pilot"]
