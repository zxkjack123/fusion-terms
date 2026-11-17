from __future__ import annotations

import json
from pathlib import Path

from scripts.paper_audit import (
    build_parser,
    dump_json,
    main,
    render_markdown,
    run_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_DIR = REPO_ROOT / "terms" / "registry"

INTEGRITY_KEYS = (
    "alias_orphans",
    "definition_orphans",
    "evidence_orphans",
    "concepts_without_alias",
    "concepts_without_definition",
    "concepts_without_evidence",
)


def _write_fixture(root: Path) -> Path:
    """A tiny registry exercising comment lines, 4-/5-column aliases and orphans."""
    registry = root / "registry"
    registry.mkdir(parents=True)
    (registry / "concepts.tsv").write_text(
        "# concept_id\tcategory\tpreferred_zh\tpreferred_en\tpreferred_abbr"
        "\tstatus\tnotes\tsource\n"
        "# second header comment line (multi-line header)\n"
        "\n"
        "alpha\tconcept\t阿尔法\talpha\t\tactive\tnotes\tcorpus\n"
        "beta\tconcept\t\tbeta\t\tactive\tnotes\tcorpus\n"
        "gamma\tconcept\t伽马\tgamma\t\tactive\tnotes\tIAEA-safety-glossary\n",
        encoding="utf-8",
    )
    (registry / "aliases.tsv").write_text(
        "# alias\tconcept_id\tlang\tkind\tcomment\n"
        "alpha\talpha\ten\tpreferred\n"
        "alpha-variant\talpha\ten\talias\tvariant comment\n"
        "ghost\tmissing-concept\ten\talias\n",
        encoding="utf-8",
    )
    (registry / "definitions.tsv").write_text(
        "# concept_id\tlang\tdefinition\tsource\n"
        "alpha\ten\tA definition\thttps://example.org/alpha\n"
        "alpha\tzh\t定义\tcorpus\n",
        encoding="utf-8",
    )
    (registry / "evidence.tsv").write_text(
        "# concept_id\tsource\tquote\tadded_by\tadded_at\n"
        "alpha\thttps://example.org/alpha\tquoted text\t\t2026-01-01\n"
        "ghost\thttps://example.org/ghost\t\t\t2026-01-01\n",
        encoding="utf-8",
    )
    return registry


def test_real_registry_counts_and_integrity():
    payload = run_audit(REGISTRY_DIR)

    counts = payload["counts"]
    assert counts["concepts"] > 0
    assert counts["aliases_raw_rows"] > 0
    assert counts["definitions"] > 0
    assert counts["evidence_rows"] > 0
    assert counts["concepts_unique_id"] == counts["concepts"]
    assert counts["definitions_en"] + counts["definitions_zh"] == counts["definitions"]
    assert (
        counts["evidence_with_quote"] + counts["evidence_empty_quote"]
        == (counts["evidence_rows"])
    )

    assert set(payload["integrity"]) == set(INTEGRITY_KEYS)
    assert payload["integrity"] == dict.fromkeys(INTEGRITY_KEYS, 0)
    assert payload["missing_files"] == []


def test_real_registry_distributions_sum_to_totals():
    payload = run_audit(REGISTRY_DIR)

    assert sum(payload["alias_kind"].values()) == payload["counts"]["aliases_raw_rows"]
    assert sum(payload["alias_lang"].values()) == payload["counts"]["aliases_raw_rows"]
    assert sum(payload["concept_source"].values()) == payload["counts"]["concepts"]
    assert (
        sum(payload["definition_source"].values()) == payload["counts"]["definitions"]
    )
    assert (
        sum(payload["evidence_source_class"].values())
        == (payload["counts"]["evidence_rows"])
    )
    assert "url_keyed" in payload["definition_source"]


def test_json_round_trip_and_stable_key_order():
    payload = run_audit(REGISTRY_DIR)

    text = dump_json(payload)
    reparsed = json.loads(text)
    assert reparsed == payload
    assert dump_json(reparsed) == text
    # sort_keys=True means the serialised order is the sorted key order.
    assert list(reparsed.keys()) == sorted(reparsed.keys())


def test_markdown_summary_carries_the_numbers():
    payload = run_audit(REGISTRY_DIR)
    markdown = render_markdown(payload)
    assert f"`concepts` | {payload['counts']['concepts']} |" in markdown
    assert "## Integrity" in markdown
    assert "## Derived rates" in markdown


def test_synthetic_fixture_counts_and_orphans(tmp_path: Path):
    payload = run_audit(_write_fixture(tmp_path))

    counts = payload["counts"]
    assert counts["concepts"] == 3
    assert counts["concepts_unique_id"] == 3
    assert counts["aliases_raw_rows"] == 3
    assert counts["aliases_unique_pairs"] == 3
    assert counts["aliases_duplicate_pairs"] == 0
    assert counts["definitions"] == 2
    assert counts["definitions_en"] == 1
    assert counts["definitions_zh"] == 1
    assert counts["evidence_rows"] == 2
    assert counts["evidence_with_quote"] == 1
    assert counts["evidence_empty_quote"] == 1
    assert counts["concepts_empty_preferred_zh"] == 1
    assert counts["concepts_empty_preferred_en"] == 0

    integrity = payload["integrity"]
    assert integrity["alias_orphans"] == 1
    assert integrity["evidence_orphans"] == 1
    assert integrity["definition_orphans"] == 0
    assert integrity["concepts_without_alias"] == 2
    assert integrity["concepts_without_definition"] == 2
    assert integrity["concepts_without_evidence"] == 2

    # URLs are folded into one bucket for definitions, evidence keeps its classes.
    assert payload["definition_source"] == {"corpus": 1, "url_keyed": 1}
    assert payload["evidence_source_class"] == {"http": 2}


def test_synthetic_fixture_alias_kind_conflict(tmp_path: Path):
    registry = _write_fixture(tmp_path)
    (registry / "aliases.tsv").write_text(
        "# alias\tconcept_id\tlang\tkind\tcomment\n"
        "alpha\talpha\ten\talias\n"
        "alpha\talpha\ten\tforbidden\tconflict\n",
        encoding="utf-8",
    )
    payload = run_audit(registry)

    assert payload["counts"]["aliases_raw_rows"] == 2
    assert payload["counts"]["aliases_unique_pairs"] == 1
    assert payload["counts"]["aliases_duplicate_pairs"] == 1
    conflicts = payload["alias_kind_conflicts"]
    assert conflicts["duplicate_pairs"] == 1
    assert conflicts["conflicting_pairs"] == 1
    assert conflicts["pairs"] == [
        {"alias": "alpha", "concept_id": "alpha", "kinds": ["alias", "forbidden"]}
    ]


def test_missing_registry_files_are_reported(tmp_path: Path):
    payload = run_audit(tmp_path / "does-not-exist")
    assert payload["missing_files"] == [
        "concepts.tsv",
        "aliases.tsv",
        "definitions.tsv",
        "evidence.tsv",
    ]
    assert payload["counts"]["concepts"] == 0


def test_strict_exit_code(tmp_path: Path):
    assert (
        main(
            [
                "--registry-dir",
                str(REGISTRY_DIR),
                "--out-json",
                str(tmp_path / "ok.json"),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "--registry-dir",
                str(REGISTRY_DIR),
                "--strict",
                "--out-json",
                str(tmp_path / "ok2.json"),
            ]
        )
        == 0
    )

    fixture = _write_fixture(tmp_path / "fixture")
    assert (
        main(
            [
                "--registry-dir",
                str(fixture),
                "--strict",
                "--out-json",
                str(tmp_path / "fixture.json"),
            ]
        )
        == 1
    )
    assert (
        main(
            [
                "--registry-dir",
                str(tmp_path / "missing"),
                "--strict",
                "--out-json",
                str(tmp_path / "missing.json"),
            ]
        )
        == 1
    )


def test_defaults_and_options():
    args = build_parser().parse_args([])
    assert args.registry_dir == Path("terms/registry")
    assert args.out_json is None
    assert args.out_md is None
    assert args.strict is False
