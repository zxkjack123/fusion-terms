#!/usr/bin/env python3
r"""Build a reproducible, stratified gold-set **sampling frame** (no labels).

    python3 scripts/sample_gold.py --out-dir evaluation/gold/pilot --size pilot --seed 20261105
    python3 scripts/sample_gold.py --out-dir evaluation/gold/v1    --size main  --seed 20261105

This script selects items and writes payloads.  It **never** invents labels:
the output carries ``"labels_present": false`` and no annotation field.

Strata and targets
------------------
===================  ================================================  =====  ====
stratum id           definition                                       pilot  main
===================  ================================================  =====  ====
``S1_authoritative`` concept ``source`` in the three named glossaries     10    80
``S2_corpus``        concept ``source`` == ``corpus``                     12   100
``S3_alias``         alias row ``kind`` == ``alias``                       6    60
``S4_deprecated``    alias row ``kind`` == ``deprecated``                  4    40
``S5_forbidden``     alias row ``kind`` == ``forbidden``                   8    80
``S6_ambiguous``     concept whose evidence rows are *all* quote-empty,   0    40
                     or alias row ``lang`` in {``mixed``, ``unknown``}
===================  ================================================  =====  ====

Item construction (Unit A — term pair)
--------------------------------------
* concept-anchored (S1, S2, and the concept branch of S6): pair
  ``preferred_zh`` (lang ``zh``) with ``preferred_en`` (lang ``en``); skip when
  either preferred form is empty.
* alias-anchored (S3–S5, and the alias branch of S6): pair the alias surface
  form with the concept's ``preferred_zh`` when ``alias.lang == zh`` else with
  ``preferred_en`` (this is the "matching-language preferred form"; ``mixed``
  and ``unknown`` therefore anchor on the English form).  Skip when the
  preferred form is empty or identical to the alias.

Determinism
-----------
Candidate pools are sorted by the stable key ``(concept_id, alias, lang, kind)``
before sampling; selection uses a private ``random.Random(seed)`` (no global
randomness, no ``hash()``).  Two runs with the same seed and the same input
produce byte-identical ``items.tsv`` and ``sampling_manifest.tsv``.

``source_class`` column
-----------------------
The provenance value used for stratification: the concept ``source`` for
concept-anchored items, the alias ``kind`` for alias-anchored items, and for
S6 the alias ``lang`` for the alias branch or the literal ``low_evidence`` for
the concept branch (evidence rows all quote-empty).

Shortfall
---------
When a stratum cannot reach its target after filtering, fewer items are emitted
(duplicates are never created to pad a count).  The deficit is recorded per
stratum in ``sampling_report.json`` and, when non-zero, as trailing
``#`` comment lines in ``sampling_manifest.tsv``.

Outputs (into ``--out-dir``)
----------------------------
``items.tsv``             ``item_id, unit, concept_id, form_a, lang_a, form_b,
                          lang_b, definition, source_class, stratum, row_hash``
``sampling_manifest.tsv`` ``item_id, stratum, source_table, source_row_hash, seed``
``sampling_report.json``  seed, size, targets, achieved, shortfall, input
                          hashes, python version, ``labels_present: false``

``row_hash`` is the SHA256 of the canonical source row joined by tabs — i.e.
the exact data line of the source table, so ``grep`` + ``sha256sum`` reproduces
it from the frozen snapshot.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY_DIR = Path("terms/registry")
SCHEMA = "fusion-terms/gold-sampling/1"

REGISTRY_FILES = ("concepts.tsv", "aliases.tsv", "definitions.tsv", "evidence.tsv")
# Schema widths: concept rows are padded to 8, alias rows to 5 (comment optional).
TABLE_WIDTH = {
    "concepts.tsv": 8,
    "aliases.tsv": 5,
    "definitions.tsv": 4,
    "evidence.tsv": 5,
}

AUTHORITATIVE_CONCEPT_SOURCES = frozenset(
    {"IAEA-safety-glossary", "GB/T-4960.9", "ITER-glossary"}
)

UNIT = "A_term_pair"

STRATA = (
    "S1_authoritative",
    "S2_corpus",
    "S3_alias",
    "S4_deprecated",
    "S5_forbidden",
    "S6_ambiguous",
)

TARGETS: dict[str, dict[str, int]] = {
    "pilot": {
        "S1_authoritative": 10,
        "S2_corpus": 12,
        "S3_alias": 6,
        "S4_deprecated": 4,
        "S5_forbidden": 8,
        "S6_ambiguous": 0,
    },
    "main": {
        "S1_authoritative": 80,
        "S2_corpus": 100,
        "S3_alias": 60,
        "S4_deprecated": 40,
        "S5_forbidden": 80,
        "S6_ambiguous": 40,
    },
}

ITEMS_HEADER = (
    "item_id",
    "unit",
    "concept_id",
    "form_a",
    "lang_a",
    "form_b",
    "lang_b",
    "definition",
    "source_class",
    "stratum",
    "row_hash",
)
MANIFEST_HEADER = ("item_id", "stratum", "source_table", "source_row_hash", "seed")


def read_rows(path: Path, width: int) -> list[tuple[list[str], str]]:
    """Return ``(fields, row_hash)`` for each data row of ``path``.

    ``row_hash`` is SHA256 over the tab-joined fields, i.e. the exact data line.
    Rows with fewer than ``width`` fields are padded (the raw line is retained
    for hashing only through the fields actually present).
    """
    rows: list[tuple[list[str], str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split("\t")
        digest = hashlib.sha256("\t".join(fields).encode("utf-8")).hexdigest()
        if len(fields) < width:
            fields = fields + [""] * (width - len(fields))
        rows.append((fields, digest))
    return rows


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Candidate:
    """One Unit-A term pair candidate for a stratum."""

    __slots__ = (
        "concept_id",
        "form_a",
        "lang_a",
        "form_b",
        "lang_b",
        "source_class",
        "source_table",
        "row_hash",
        "sort_key",
    )

    def __init__(
        self,
        *,
        concept_id: str,
        form_a: str,
        lang_a: str,
        form_b: str,
        lang_b: str,
        source_class: str,
        source_table: str,
        row_hash: str,
        sort_key: tuple[str, str, str, str],
    ) -> None:
        self.concept_id = concept_id
        self.form_a = form_a
        self.lang_a = lang_a
        self.form_b = form_b
        self.lang_b = lang_b
        self.source_class = source_class
        self.source_table = source_table
        self.row_hash = row_hash
        self.sort_key = sort_key


def _concept_candidate(
    concept: list[str], row_hash: str, source_class: str
) -> Candidate | None:
    """Pair ``preferred_zh`` with ``preferred_en``; ``None`` when either is empty."""
    concept_id, preferred_zh, preferred_en = concept[0], concept[2], concept[3]
    if not preferred_zh.strip() or not preferred_en.strip():
        return None
    return Candidate(
        concept_id=concept_id,
        form_a=preferred_zh,
        lang_a="zh",
        form_b=preferred_en,
        lang_b="en",
        source_class=source_class,
        source_table="concepts.tsv",
        row_hash=row_hash,
        sort_key=(concept_id, "", "", ""),
    )


def _alias_candidate(
    alias: list[str],
    row_hash: str,
    concept: list[str],
) -> Candidate | None:
    """Pair an alias surface form with the concept's matching-language preferred form."""
    surface, concept_id, lang, kind = alias[0], alias[1], alias[2], alias[3]
    preferred = concept[2] if lang == "zh" else concept[3]
    lang_b = "zh" if lang == "zh" else "en"
    if not preferred.strip() or preferred == surface:
        return None
    return Candidate(
        concept_id=concept_id,
        form_a=surface,
        lang_a=lang,
        form_b=preferred,
        lang_b=lang_b,
        source_class=kind,
        source_table="aliases.tsv",
        row_hash=row_hash,
        sort_key=(concept_id, surface, lang, kind),
    )


def build_candidates(
    registry_dir: Path,
) -> dict[str, list[Candidate]]:
    """Return the candidate pool for every stratum (each list pre-sorted)."""
    concepts = read_rows(registry_dir / "concepts.tsv", TABLE_WIDTH["concepts.tsv"])
    aliases = read_rows(registry_dir / "aliases.tsv", TABLE_WIDTH["aliases.tsv"])
    evidence = read_rows(registry_dir / "evidence.tsv", TABLE_WIDTH["evidence.tsv"])

    concept_by_id: dict[str, list[str]] = {row[0]: row for row, _ in concepts}
    concept_hash_by_id: dict[str, str] = {row[0]: digest for row, digest in concepts}
    evidence_by_concept: dict[str, list[str]] = {}
    for row, _ in evidence:
        evidence_by_concept.setdefault(row[0], []).append(row[2])

    pools: dict[str, list[Candidate]] = {stratum: [] for stratum in STRATA}

    # S1 / S2 — concept-anchored, stratified by concept `source`.
    for row, digest in concepts:
        source = row[7]
        if source in AUTHORITATIVE_CONCEPT_SOURCES:
            candidate = _concept_candidate(row, digest, source)
            if candidate is not None:
                pools["S1_authoritative"].append(candidate)
        if source == "corpus":
            candidate = _concept_candidate(row, digest, source)
            if candidate is not None:
                pools["S2_corpus"].append(candidate)

    # S3 / S4 / S5 — alias-anchored, stratified by alias `kind`.
    kind_to_stratum = {
        "alias": "S3_alias",
        "deprecated": "S4_deprecated",
        "forbidden": "S5_forbidden",
    }
    for row, digest in aliases:
        concept = concept_by_id.get(row[1])
        if concept is None:
            continue
        stratum = kind_to_stratum.get(row[3])
        if stratum is not None:
            candidate = _alias_candidate(row, digest, concept)
            if candidate is not None:
                pools[stratum].append(candidate)

    # S6 — ambiguous: all-quote-empty concepts, or mixed/unknown-language aliases.
    for concept_id, quotes in evidence_by_concept.items():
        concept = concept_by_id.get(concept_id)
        if concept is None or not quotes:
            continue
        if all(not quote.strip() for quote in quotes):
            digest = concept_hash_by_id[concept_id]
            candidate = _concept_candidate(concept, digest, "low_evidence")
            if candidate is not None:
                pools["S6_ambiguous"].append(candidate)
    for row, digest in aliases:
        if row[2] not in ("mixed", "unknown"):
            continue
        concept = concept_by_id.get(row[1])
        if concept is None:
            continue
        candidate = _alias_candidate(row, digest, concept)
        if candidate is not None:
            pools["S6_ambiguous"].append(candidate)

    for pool in pools.values():
        pool.sort(key=lambda candidate: candidate.sort_key)
        _dedupe(pool)
    return pools


def _dedupe(pool: list[Candidate]) -> None:
    """Drop later duplicates of an identical item (same provenance and payload).

    The registry contains one exactly duplicated alias row (``bolometry``);
    identical items must not both appear in the frame.
    """
    seen: set[tuple[str, ...]] = set()
    unique: list[Candidate] = []
    for candidate in pool:
        identity = (
            candidate.concept_id,
            candidate.form_a,
            candidate.lang_a,
            candidate.form_b,
            candidate.lang_b,
            candidate.source_class,
            candidate.row_hash,
        )
        if identity in seen:
            continue
        seen.add(identity)
        unique.append(candidate)
    pool[:] = unique


def sample_pool(
    pool: list[Candidate], target: int, rng: random.Random
) -> list[Candidate]:
    """Select up to ``target`` candidates; never duplicate to reach the target."""
    if target <= 0:
        return []
    if len(pool) <= target:
        selected = list(pool)
    else:
        selected = rng.sample(pool, target)
    selected.sort(key=lambda candidate: candidate.sort_key)
    return selected


def build_frame(
    registry_dir: Path, size: str, seed: int
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict]:
    """Build ``(items, manifest, report)`` for the requested ``size``."""
    targets = TARGETS[size]
    rng = random.Random(seed)
    pools = build_candidates(registry_dir)

    items: list[dict[str, str]] = []
    manifest: list[dict[str, str]] = []
    achieved: dict[str, int] = {}
    shortfall: dict[str, int] = {}

    for stratum in STRATA:
        target = targets[stratum]
        selected = sample_pool(pools[stratum], target, rng)
        achieved[stratum] = len(selected)
        shortfall[stratum] = max(0, target - len(selected))
        for index, candidate in enumerate(selected, start=1):
            item_id = f"G-{stratum}-{index:04d}"
            items.append(
                {
                    "item_id": item_id,
                    "unit": UNIT,
                    "concept_id": candidate.concept_id,
                    "form_a": candidate.form_a,
                    "lang_a": candidate.lang_a,
                    "form_b": candidate.form_b,
                    "lang_b": candidate.lang_b,
                    "definition": "",
                    "source_class": candidate.source_class,
                    "stratum": stratum,
                    "row_hash": candidate.row_hash,
                }
            )
            manifest.append(
                {
                    "item_id": item_id,
                    "stratum": stratum,
                    "source_table": candidate.source_table,
                    "source_row_hash": candidate.row_hash,
                    "seed": str(seed),
                }
            )

    input_sha256 = {
        str(registry_dir / name): sha256_file(registry_dir / name)
        for name in REGISTRY_FILES
        if (registry_dir / name).is_file()
    }
    report = {
        "schema": SCHEMA,
        "seed": seed,
        "size": size,
        "targets": targets,
        "achieved": achieved,
        "shortfall": shortfall,
        "input_sha256": dict(sorted(input_sha256.items())),
        "python_version": platform.python_version(),
        "labels_present": False,
    }
    return items, manifest, report


def _write_tsv(
    path: Path,
    header: tuple[str, ...],
    rows: list[dict[str, str]],
    comments: list[str] | None = None,
) -> None:
    lines = ["\t".join(header)]
    lines.extend("\t".join(row[column] for column in header) for row in rows)
    if comments:
        # Recorded after the data block so that the header stays the first line.
        lines.extend(comments)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_outputs(
    out_dir: Path,
    items: list[dict[str, str]],
    manifest: list[dict[str, str]],
    report: dict,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_tsv(out_dir / "items.tsv", ITEMS_HEADER, items)
    shortfall_comments = [
        f"# shortfall\t{stratum}\t{report['shortfall'][stratum]}"
        for stratum in STRATA
        if report["shortfall"].get(stratum)
    ]
    _write_tsv(
        out_dir / "sampling_manifest.tsv",
        MANIFEST_HEADER,
        manifest,
        comments=shortfall_comments,
    )
    (out_dir / "sampling_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Produce a reproducible stratified gold-set sampling frame "
            "(selection only; no labels are invented)."
        )
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        required=True,
        metavar="PATH",
        help="directory to write items.tsv, sampling_manifest.tsv, sampling_report.json",
    )
    parser.add_argument(
        "--size",
        choices=sorted(TARGETS),
        required=True,
        help="target size profile",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=20261105,
        help="sampling seed recorded in the manifest (default: 20261105)",
    )
    parser.add_argument(
        "--registry-dir",
        type=Path,
        default=DEFAULT_REGISTRY_DIR,
        metavar="PATH",
        help="directory holding the four registry TSVs (default: terms/registry)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    missing = [
        name
        for name in ("concepts.tsv", "aliases.tsv", "evidence.tsv")
        if not (args.registry_dir / name).is_file()
    ]
    if missing:
        print(
            f"sample_gold: missing registry input(s): {', '.join(missing)}",
            file=sys.stderr,
        )
        return 2

    items, manifest, report = build_frame(args.registry_dir, args.size, args.seed)
    write_outputs(args.out_dir, items, manifest, report)

    total = sum(report["achieved"].values())
    print(f"sample_gold: size={args.size} seed={args.seed} items={total}")
    for stratum in STRATA:
        target = report["targets"][stratum]
        got = report["achieved"][stratum]
        note = "" if got == target else f"  (shortfall {target - got})"
        print(f"  {stratum:<18} {got:>4}/{target:<4}{note}")
    print(
        f"  wrote {args.out_dir}/items.tsv, sampling_manifest.tsv, sampling_report.json"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
