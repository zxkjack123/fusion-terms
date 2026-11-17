#!/usr/bin/env python3
r"""Reproduce every registry statistic quoted in the fusion-terms manuscript.

One command, pure standard library, offline, deterministic:

    python3 scripts/paper_audit.py --out-json audit.json --out-md audit.md

The payload is the machine-readable counterpart of
``docs/publication/data/freeze-baseline-2026-11-04.json`` and of
``docs/publication/01-provenance-audit.md``.  It is key-sorted so that two
runs on the same registry produce byte-identical JSON (apart from the single
``captured_at`` ISO date).

Metric contract
---------------
data row
    A physical line that is neither blank nor a ``#`` comment (comments in the
    registry TSVs are multi-line header descriptions and block separators).
fields
    A data row split on ``\t``.  Registry fields are never quoted, so a plain
    split is loss-free.  Short rows are padded with empty strings to the
    schema width of their table.

counts
    ``concepts``                  data rows in ``concepts.tsv``.
    ``concepts_unique_id``        distinct ``concept_id`` values.
    ``aliases_raw_rows``          data rows in ``aliases.tsv`` (4- or 5-column).
    ``aliases_unique_pairs``      distinct ``(alias, concept_id)`` pairs.
    ``aliases_duplicate_pairs``   ``raw_rows - unique_pairs`` (20 at freeze).
    ``definitions``/``_en``/``_zh``
                                  data rows; rows by ``lang``.
    ``evidence_rows``             data rows in ``evidence.tsv``.
    ``evidence_with_quote``       rows whose ``quote`` is non-empty after strip.
    ``evidence_empty_quote``      the complement.
    ``concepts_empty_preferred_zh``/``_en``
                                  concepts with an empty preferred form.

integrity
    Orphan counts (child row whose FK is absent from ``concepts``) and
    concept-side coverage (concept with no alias/definition/evidence row).

distributions
    Only *observed* values are reported (a class with count 0 is omitted), so
    the JSON matches the frozen baseline exactly.
    ``definition_source`` folds any ``http(s)://`` source into ``url_keyed``
    (the frozen baseline reports the 23 URL keys as a single 46-row bucket).
    ``evidence_source_class`` is ``internal`` (``internal:`` prefix), ``http``
    (``http`` prefix), ``empty`` (empty string) or ``other``.

derived_rates
    Fractions rounded to 4 decimals: evidence quote completeness, preferred-zh
    completeness, definitions from a verbatim named glossary (IAEA + GB/T +
    ITER, ``translated:*`` excluded), definitions carrying an opaque
    ``internal:`` label, evidence internal share, evidence external share.

sha256
    SHA256 of each registry table as read from disk.

git
    Best-effort provenance (short HEAD, latest tag, commits ahead of tag,
    clean-worktree flag, dirty paths).  Any git failure yields ``null`` — the
    audit never crashes because git is unavailable.

Exit codes
----------
``0``  audit succeeded.
``1``  ``--strict`` and at least one integrity counter is non-zero, or a
       registry table is missing.
``2``  input error (unreadable table).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY_DIR = Path("terms/registry")
SCHEMA = "fusion-terms/paper-audit/1"

REGISTRY_FILES = ("concepts.tsv", "aliases.tsv", "definitions.tsv", "evidence.tsv")

# Column counts of the four tables (aliases is 4 or 5; 5 is canonical).
TABLES: dict[str, int] = {
    "concepts.tsv": 8,
    "aliases.tsv": 5,
    "definitions.tsv": 4,
    "evidence.tsv": 5,
}

# Verbatim named-glossary definition sources (translated:* deliberately excluded).
NAMED_GLOSSARY_DEFINITION_SOURCES = frozenset(
    {"IAEA-safety-glossary", "GB/T-4960.9", "ITER-glossary"}
)
URL_DEFINITION_BUCKET = "url_keyed"
OPAQUE_INTERNAL_DEFINITION = "internal:dict-improvements"


def iter_data_rows(path: Path) -> list[list[str]]:
    """Return the data rows of ``path``: non-blank, non-``#`` lines split on tab."""
    rows: list[list[str]] = []
    width = TABLES.get(path.name, 0)
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split("\t")
        if width and len(fields) < width:
            fields = fields + [""] * (width - len(fields))
        rows.append(fields)
    return rows


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _round4(value: float) -> float:
    return round(value, 4)


def _rate(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return _round4(numerator / denominator)


def _classify_evidence(source: str) -> str:
    if source.startswith("internal:"):
        return "internal"
    if source.startswith("http"):
        return "http"
    if source == "":
        return "empty"
    return "other"


def _bucket_definition_source(source: str) -> str:
    if source.startswith("http"):
        return URL_DEFINITION_BUCKET
    return source


def _distribution(counts: Counter[str]) -> dict[str, int]:
    # Observed values only, sorted for deterministic key order.
    return {key: counts[key] for key in sorted(counts)}


def _git(args: list[str], cwd: Path) -> str | None:
    """Run a git subcommand; return stripped stdout or ``None`` on any failure."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def collect_git(repo_root: Path) -> dict[str, Any]:
    """Best-effort git provenance; every field is ``None`` when unavailable."""
    head = _git(["rev-parse", "--short", "HEAD"], repo_root)
    tag = _git(["describe", "--tags", "--abbrev=0"], repo_root)
    tag_commit: str | None = None
    commits_ahead: int | None = None
    if tag:
        tag_commit = _git(["rev-parse", "--short", f"{tag}^{{commit}}"], repo_root)
        ahead_raw = _git(["rev-list", "--count", f"{tag}..HEAD"], repo_root)
        if ahead_raw is not None:
            try:
                commits_ahead = int(ahead_raw)
            except ValueError:
                commits_ahead = None
    porcelain = _git(["status", "--porcelain"], repo_root)
    if porcelain is None:
        worktree_clean: bool | None = None
        dirty_paths: list[str] | None = None
    else:
        dirty_paths = porcelain.splitlines()
        worktree_clean = not dirty_paths
    return {
        "head": head,
        "latest_tag": tag,
        "latest_tag_commit": tag_commit,
        "commits_ahead_of_tag": commits_ahead,
        "worktree_clean": worktree_clean,
        "dirty_paths": dirty_paths,
    }


def run_audit(registry_dir: Path) -> dict[str, Any]:
    """Compute the full audit payload for ``registry_dir``."""
    registry_dir = Path(registry_dir)
    missing_files = [
        name for name in REGISTRY_FILES if not (registry_dir / name).is_file()
    ]

    concepts = (
        iter_data_rows(registry_dir / "concepts.tsv")
        if "concepts.tsv" not in missing_files
        else []
    )
    aliases = (
        iter_data_rows(registry_dir / "aliases.tsv")
        if "aliases.tsv" not in missing_files
        else []
    )
    definitions = (
        iter_data_rows(registry_dir / "definitions.tsv")
        if "definitions.tsv" not in missing_files
        else []
    )
    evidence = (
        iter_data_rows(registry_dir / "evidence.tsv")
        if "evidence.tsv" not in missing_files
        else []
    )

    concept_ids = [row[0] for row in concepts]
    concept_id_set = set(concept_ids)

    # ---- counts -----------------------------------------------------------
    alias_pairs = [(row[0], row[1]) for row in aliases]
    alias_pair_set = set(alias_pairs)
    definitions_en = sum(1 for row in definitions if row[1] == "en")
    definitions_zh = sum(1 for row in definitions if row[1] == "zh")
    evidence_with_quote = sum(1 for row in evidence if row[2].strip() != "")
    empty_preferred_zh = sum(1 for row in concepts if row[2].strip() == "")
    empty_preferred_en = sum(1 for row in concepts if row[3].strip() == "")

    counts = {
        "concepts": len(concepts),
        "concepts_unique_id": len(concept_id_set),
        "aliases_raw_rows": len(aliases),
        "aliases_unique_pairs": len(alias_pair_set),
        "aliases_duplicate_pairs": len(aliases) - len(alias_pair_set),
        "definitions": len(definitions),
        "definitions_en": definitions_en,
        "definitions_zh": definitions_zh,
        "evidence_rows": len(evidence),
        "evidence_with_quote": evidence_with_quote,
        "evidence_empty_quote": len(evidence) - evidence_with_quote,
        "concepts_empty_preferred_zh": empty_preferred_zh,
        "concepts_empty_preferred_en": empty_preferred_en,
    }

    # ---- integrity --------------------------------------------------------
    alias_concepts = {row[1] for row in aliases}
    definition_concepts = {row[0] for row in definitions}
    evidence_concepts = {row[0] for row in evidence}
    integrity = {
        "alias_orphans": sum(1 for row in aliases if row[1] not in concept_id_set),
        "definition_orphans": sum(
            1 for row in definitions if row[0] not in concept_id_set
        ),
        "evidence_orphans": sum(1 for row in evidence if row[0] not in concept_id_set),
        "concepts_without_alias": len(concept_id_set - alias_concepts),
        "concepts_without_definition": len(concept_id_set - definition_concepts),
        "concepts_without_evidence": len(concept_id_set - evidence_concepts),
    }

    # ---- distributions ----------------------------------------------------
    alias_kind = Counter(row[3] for row in aliases)
    alias_lang = Counter(row[2] for row in aliases)
    concept_source = Counter(row[7] for row in concepts)
    definition_source = Counter(
        _bucket_definition_source(row[3]) for row in definitions
    )
    evidence_source_class = Counter(_classify_evidence(row[1]) for row in evidence)

    # duplicate (alias, concept_id) pairs that disagree on `kind`
    kinds_by_pair: dict[tuple[str, str], set[str]] = {}
    for row in aliases:
        kinds_by_pair.setdefault((row[0], row[1]), set()).add(row[3])
    conflicting = [
        {"alias": alias, "concept_id": concept_id, "kinds": sorted(kinds)}
        for (alias, concept_id), kinds in kinds_by_pair.items()
        if len(kinds) > 1
    ]
    conflicting.sort(key=lambda item: (item["concept_id"], item["alias"]))
    alias_kind_conflicts = {
        "duplicate_pairs": counts["aliases_duplicate_pairs"],
        "conflicting_pairs": len(conflicting),
        "pairs": conflicting,
    }

    # ---- derived rates ----------------------------------------------------
    n_defs = len(definitions)
    n_evidence = len(evidence)
    named_glossary_defs = sum(
        1 for row in definitions if row[3] in NAMED_GLOSSARY_DEFINITION_SOURCES
    )
    opaque_defs = sum(1 for row in definitions if row[3] == OPAQUE_INTERNAL_DEFINITION)
    internal_evidence = evidence_source_class.get("internal", 0)
    http_evidence = evidence_source_class.get("http", 0)
    derived_rates = {
        "evidence_quote_completeness": _rate(evidence_with_quote, n_evidence),
        "preferred_zh_completeness": _rate(
            len(concepts) - empty_preferred_zh, len(concepts)
        ),
        "definitions_verbatim_named_glossary": _rate(named_glossary_defs, n_defs),
        "definitions_internal_opaque": _rate(opaque_defs, n_defs),
        "evidence_internal_share": _rate(internal_evidence, n_evidence),
        "evidence_external_share": _rate(http_evidence, n_evidence),
    }

    # ---- sha256 -----------------------------------------------------------
    sha256: dict[str, str] = {}
    for name in REGISTRY_FILES:
        path = registry_dir / name
        if path.is_file():
            sha256[str(path)] = _sha256_file(path)

    return {
        "schema": SCHEMA,
        "captured_at": datetime.date.today().isoformat(),
        "registry_dir": str(registry_dir),
        "missing_files": missing_files,
        "counts": counts,
        "integrity": integrity,
        "alias_kind": _distribution(alias_kind),
        "alias_lang": _distribution(alias_lang),
        "alias_kind_conflicts": alias_kind_conflicts,
        "concept_source": _distribution(concept_source),
        "definition_source": _distribution(definition_source),
        "evidence_source_class": _distribution(evidence_source_class),
        "derived_rates": derived_rates,
        "sha256": dict(sorted(sha256.items())),
        "git": collect_git(REPO_ROOT),
    }


def dump_json(payload: dict[str, Any]) -> str:
    """Serialise ``payload`` deterministically (sorted keys, UTF-8, 2-space)."""
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _md_table(rows: list[tuple[str, Any]]) -> list[str]:
    lines = ["| key | value |", "|---|---:|"]
    lines.extend(f"| `{key}` | {value} |" for key, value in rows)
    return lines


def render_markdown(payload: dict[str, Any]) -> str:
    """Compact human-readable summary carrying the same numbers as the JSON."""
    git = payload["git"]
    lines: list[str] = [
        "# Registry audit",
        "",
        f"- schema: `{payload['schema']}`",
        f"- captured_at: `{payload['captured_at']}`",
        f"- registry_dir: `{payload['registry_dir']}`",
        f"- missing_files: {payload['missing_files'] or 'none'}",
        "",
        "## Counts",
        "",
        *_md_table(sorted(payload["counts"].items())),
        "",
        "## Integrity",
        "",
        *_md_table(sorted(payload["integrity"].items())),
        "",
        "## Distributions",
        "",
    ]
    for section in (
        "alias_kind",
        "alias_lang",
        "concept_source",
        "definition_source",
        "evidence_source_class",
    ):
        lines.append(f"### `{section}`")
        lines.append("")
        distribution = payload[section]
        if distribution:
            lines.extend(_md_table(sorted(distribution.items())))
        else:
            lines.append("(none)")
        lines.append("")

    conflicts = payload["alias_kind_conflicts"]
    lines.extend(
        [
            "### `alias_kind_conflicts`",
            "",
            f"- duplicate `(alias, concept_id)` pairs: {conflicts['duplicate_pairs']}",
            f"- pairs disagreeing on `kind`: {conflicts['conflicting_pairs']}",
            "",
            "## Derived rates",
            "",
            *_md_table(sorted(payload["derived_rates"].items())),
            "",
            "## SHA256",
            "",
            *_md_table(sorted(payload["sha256"].items())),
            "",
            "## Git",
            "",
            *_md_table(sorted(git.items())),
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def _strict_failures(payload: dict[str, Any]) -> list[str]:
    failures = [f"missing registry file: {name}" for name in payload["missing_files"]]
    failures.extend(
        f"integrity {key} = {value}"
        for key, value in sorted(payload["integrity"].items())
        if value != 0
    )
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Reproduce every statistic quoted in the fusion-terms manuscript "
            "(read-only, deterministic, offline)."
        )
    )
    parser.add_argument(
        "--registry-dir",
        type=Path,
        default=DEFAULT_REGISTRY_DIR,
        metavar="PATH",
        help="directory holding the four registry TSVs (default: terms/registry)",
    )
    parser.add_argument(
        "--out-json",
        type=Path,
        default=None,
        metavar="PATH",
        help="write the full JSON payload to PATH",
    )
    parser.add_argument(
        "--out-md",
        type=Path,
        default=None,
        metavar="PATH",
        help="write a compact markdown summary to PATH",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help=(
            "exit 1 when any integrity counter is non-zero or a registry table "
            "is missing"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        payload = run_audit(args.registry_dir)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"paper_audit: cannot read registry: {exc}", file=sys.stderr)
        return 2

    rendered = dump_json(payload)

    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(rendered, encoding="utf-8")
    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(render_markdown(payload), encoding="utf-8")

    if args.out_json is None:
        sys.stdout.write(rendered)
    else:
        counts = payload["counts"]
        print(
            "paper_audit: "
            f"{counts['concepts']} concepts, "
            f"{counts['aliases_unique_pairs']} unique alias pairs, "
            f"{counts['definitions']} definitions, "
            f"{counts['evidence_rows']} evidence rows"
        )

    if args.strict:
        failures = _strict_failures(payload)
        if failures:
            print("paper_audit: --strict FAILED", file=sys.stderr)
            for failure in failures:
                print(f"  {failure}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
