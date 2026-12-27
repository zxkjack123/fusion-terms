from __future__ import annotations

import argparse
import re
import unicodedata
import warnings
from dataclasses import dataclass
from pathlib import Path

from pipeline.common import load_simple_list


CONCEPT_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# --- O-6 / #5315 guard rails -------------------------------------------------
# Uppercase tokens are treated as acronyms when auditing translated zh rows.
ACRONYM_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,12}\b")


# Allowed provenance values for the concepts.tsv ``source`` column.
# Use a prefix-based allowlist so that ``GB/T-4960.x`` variants all pass.
_ALLOWED_SOURCE_PREFIXES = ("corpus", "GB/T-", "ITER-", "IAEA-", "FITZPATRICK-", "")

# Allowed values for the concepts.tsv ``category`` column (T4973 T0.9).
# Keep in sync with the categories actually used in terms/registry/concepts.tsv.
_ALLOWED_CATEGORIES = frozenset(
    {
        "concept",
        "nuclear-fusion",
        "metric",
        "method",
        "code",
        "device",
        "system",
        "material",
        "diagnostic",
        "company",
        "organization",
        "doc",
        "limit",
        "effect",
        "facility",
        "principle",
    }
)

# Exact column counts for the registry tables. Rows deviating from these counts
# are the "silently passing" malformed shapes fixed in T0.4/T0.5/T0.8; they must
# fail hard instead of being silently accepted (T4973 T0.9).
_CONCEPT_COLUMN_COUNT = 8
_EVIDENCE_COLUMN_COUNT = 5


@dataclass(frozen=True)
class Row:
    path: Path
    lineno: int
    fields: list[str]


def _iter_tsv_rows(path: Path) -> list[Row]:
    if not path.exists():
        return []

    try:
        lines = path.read_text("utf-8").splitlines()
    except UnicodeDecodeError as e:
        raise SystemExit(
            f"registry validation failed: {path} is not valid UTF-8 ({e}). "
            "Tip: re-save this TSV as UTF-8 without BOM."
        ) from e

    rows: list[Row] = []
    for lineno, line in enumerate(lines, start=1):
        s = line.strip("\n")
        if not s.strip() or s.lstrip().startswith("#"):
            continue
        fields = [c.strip() for c in s.split("\t")]
        rows.append(Row(path=path, lineno=lineno, fields=fields))
    return rows


def _control_or_invisible_desc(s: str) -> list[str]:
    bad: list[str] = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat.startswith("C"):
            name = unicodedata.name(ch, "<unknown>")
            bad.append(f"U+{ord(ch):04X} {name} ({cat})")
    return bad


def _fail(path: Path, lineno: int, msg: str) -> None:
    raise SystemExit(f"registry validation failed: {path}:{lineno}: {msg}")


def validate_registry(terms_dir: Path) -> None:
    registry_dir = terms_dir / "registry"
    concepts_path = registry_dir / "concepts.tsv"
    aliases_path = registry_dir / "aliases.tsv"
    evidence_path = registry_dir / "evidence.tsv"

    concepts_rows = _iter_tsv_rows(concepts_path)
    aliases_rows = _iter_tsv_rows(aliases_path)
    evidence_rows = _iter_tsv_rows(evidence_path)

    if not concepts_rows:
        raise SystemExit(
            f"registry validation failed: missing or empty {concepts_path}"
        )
    if not aliases_rows:
        raise SystemExit(f"registry validation failed: missing or empty {aliases_path}")
    if not evidence_rows:
        raise SystemExit(
            f"registry validation failed: missing or empty {evidence_path}"
        )

    # ---- concepts.tsv ----
    concept_ids: set[str] = set()
    concept_preferred_zh: dict[str, str] = {}
    concept_preferred_en: dict[str, str] = {}
    for r in concepts_rows:
        if len(r.fields) < 2:
            _fail(r.path, r.lineno, "expected at least 2 columns: concept_id, category")
        concept_id = r.fields[0]

        bad = _control_or_invisible_desc(concept_id)
        if bad:
            _fail(
                r.path,
                r.lineno,
                f"concept_id contains control/invisible chars: {', '.join(bad)}",
            )

        if not CONCEPT_ID_RE.match(concept_id):
            _fail(
                r.path,
                r.lineno,
                f"invalid concept_id {concept_id!r} (expected lowercase letters/digits with hyphens)",
            )
        if concept_id in concept_ids:
            _fail(r.path, r.lineno, f"duplicate concept_id {concept_id!r}")
        concept_ids.add(concept_id)
        concept_preferred_zh[concept_id] = (
            r.fields[2].strip() if len(r.fields) >= 3 else ""
        )
        concept_preferred_en[concept_id] = (
            r.fields[3].strip() if len(r.fields) >= 4 else ""
        )

        # Validate source column (8th field, index 7) if present.
        source = r.fields[7].strip() if len(r.fields) >= 8 else ""
        if source and not any(
            source.startswith(pfx) for pfx in _ALLOWED_SOURCE_PREFIXES if pfx
        ):
            warnings.warn(
                f"validate_registry: unknown source {source!r} at "
                f"{r.path}:{r.lineno} (allowed prefixes: {_ALLOWED_SOURCE_PREFIXES})",
                RuntimeWarning,
                stacklevel=2,
            )

    # ---- aliases.tsv ----
    allowed_kinds = {"preferred", "alias", "deprecated", "forbidden"}
    allowed_langs = {"zh", "en", "abbr", "mixed", "unknown"}

    alias_to_concept: dict[str, str] = {}
    forbidden_or_deprecated: set[str] = set()
    alias_pair_kind: dict[tuple[str, str], str] = {}
    concepts_with_preferred: set[str] = set()

    for r in aliases_rows:
        if len(r.fields) < 4:
            _fail(
                r.path,
                r.lineno,
                "expected at least 4 columns: alias, concept_id, lang, kind",
            )
        alias, concept_id, lang, kind = (
            r.fields[0],
            r.fields[1],
            r.fields[2],
            r.fields[3],
        )

        for label, value in [
            ("alias", alias),
            ("concept_id", concept_id),
            ("lang", lang),
            ("kind", kind),
        ]:
            bad = _control_or_invisible_desc(value)
            if bad:
                _fail(
                    r.path,
                    r.lineno,
                    f"{label} contains control/invisible chars: {', '.join(bad)}",
                )

        if not alias:
            _fail(r.path, r.lineno, "alias is empty")
        if concept_id not in concept_ids:
            _fail(r.path, r.lineno, f"unknown concept_id {concept_id!r}")
        if lang not in allowed_langs:
            _fail(
                r.path,
                r.lineno,
                f"invalid lang {lang!r} (allowed: {sorted(allowed_langs)})",
            )
        if kind not in allowed_kinds:
            _fail(
                r.path,
                r.lineno,
                f"invalid kind {kind!r} (allowed: {sorted(allowed_kinds)})",
            )

        if kind in {"forbidden", "deprecated"}:
            forbidden_or_deprecated.add(alias)
        if kind == "preferred":
            concepts_with_preferred.add(concept_id)

        # O-6 / #5315: a zh/preferred alias must not contradict the concept's own
        # preferred_zh (prevents the "two canonical Chinese names" class of defect).
        if kind == "preferred" and lang == "zh":
            concept_zh = concept_preferred_zh.get(concept_id, "")
            if concept_zh and concept_zh != alias:
                _fail(
                    r.path,
                    r.lineno,
                    f"zh/preferred alias {alias!r} contradicts concepts.preferred_zh "
                    f"{concept_zh!r} for concept {concept_id!r}",
                )

        # Alias must map to exactly one concept (avoid drift).
        if alias in alias_to_concept and alias_to_concept[alias] != concept_id:
            _fail(
                r.path,
                r.lineno,
                f"alias {alias!r} maps to multiple concept_ids: {alias_to_concept[alias]!r} and {concept_id!r}",
            )
        alias_to_concept.setdefault(alias, concept_id)

        # O-7 / T-6185: one (alias, concept_id) pair must carry ONE kind. A
        # batch import once re-attached a string as `alias` while the governing
        # row still said `forbidden`/`deprecated`, so the checker could no longer
        # tell whether the string was approved. The ruling row wins; the
        # permissive duplicate has to go.
        pair = (alias, concept_id)
        if pair in alias_pair_kind and alias_pair_kind[pair] != kind:
            _fail(
                r.path,
                r.lineno,
                f"alias {alias!r} for concept {concept_id!r} declared twice with "
                f"conflicting kinds: {alias_pair_kind[pair]!r} and {kind!r}",
            )
        alias_pair_kind.setdefault(pair, kind)

    missing_preferred = sorted(concept_ids - concepts_with_preferred)
    if missing_preferred:
        preview = ", ".join(repr(x) for x in missing_preferred[:10])
        more = (
            ""
            if len(missing_preferred) <= 10
            else f" ... (+{len(missing_preferred) - 10} more)"
        )
        _fail(
            aliases_path,
            1,
            f"concepts without preferred alias: {preview}{more}",
        )

    # ---- evidence.tsv ----
    evidence_concept_ids: set[str] = set()
    for r in evidence_rows:
        if len(r.fields) < 2:
            _fail(r.path, r.lineno, "expected at least 2 columns: concept_id, source")
        concept_id, source = r.fields[0], r.fields[1]

        for label, value in [("concept_id", concept_id), ("source", source)]:
            bad = _control_or_invisible_desc(value)
            if bad:
                _fail(
                    r.path,
                    r.lineno,
                    f"{label} contains control/invisible chars: {', '.join(bad)}",
                )

        if concept_id not in concept_ids:
            _fail(r.path, r.lineno, f"unknown concept_id {concept_id!r}")
        if not source:
            _fail(r.path, r.lineno, "source is empty")
        if source.startswith("internal:TODO"):
            _fail(
                r.path,
                r.lineno,
                f"placeholder evidence source not allowed: {source!r}",
            )
        evidence_concept_ids.add(concept_id)

    missing_evidence = sorted(concept_ids - evidence_concept_ids)
    if missing_evidence:
        preview = ", ".join(repr(x) for x in missing_evidence[:10])
        more = (
            ""
            if len(missing_evidence) <= 10
            else f" ... (+{len(missing_evidence) - 10} more)"
        )
        _fail(
            evidence_path,
            1,
            f"concepts without evidence rows: {preview}{more}",
        )

    # ---- definitions.tsv (optional) ----
    definitions_path = registry_dir / "definitions.tsv"
    definitions_rows = _iter_tsv_rows(definitions_path)
    allowed_def_langs = {"zh", "en"}
    definitions_count = 0
    seen_defs: set[tuple[str, str]] = set()
    zh_definitions: dict[str, tuple[str, str, Path, int]] = {}
    en_definitions: dict[str, str] = {}
    for r in definitions_rows:
        if len(r.fields) != 4:
            _fail(
                r.path,
                r.lineno,
                f"expected 4 columns: concept_id, lang, definition, source (got {len(r.fields)})",
            )
        cid, lang, defn = r.fields[0], r.fields[1], r.fields[2]
        source = r.fields[3] if len(r.fields) > 3 else ""
        if cid not in concept_ids:
            _fail(r.path, r.lineno, f"unknown concept_id {cid!r}")
        if lang not in allowed_def_langs:
            _fail(
                r.path,
                r.lineno,
                f"invalid lang {lang!r} (allowed: {sorted(allowed_def_langs)})",
            )
        if not defn:
            _fail(r.path, r.lineno, "definition is empty")
        if not source.strip():
            _fail(r.path, r.lineno, "source is empty")
        if (cid, lang) in seen_defs:
            _fail(
                r.path,
                r.lineno,
                f"duplicate definition for ({cid!r}, {lang!r})",
            )
        seen_defs.add((cid, lang))
        if lang == "zh":
            zh_definitions[cid] = (defn, source, r.path, r.lineno)
        elif lang == "en":
            en_definitions[cid] = defn
        definitions_count += 1

    # ---- translated zh must not introduce acronyms absent from en / preferred_en ----
    for cid, (defn, source, path, lineno) in zh_definitions.items():
        if not source.startswith("translated:"):
            continue
        allowed = set(ACRONYM_RE.findall(en_definitions.get(cid, ""))) | set(
            ACRONYM_RE.findall(concept_preferred_en.get(cid, ""))
        )
        extra = sorted(set(ACRONYM_RE.findall(defn)) - allowed)
        if extra:
            _fail(
                path,
                lineno,
                "translated zh definition introduces acronym(s) absent from "
                f"en/preferred_en: {', '.join(extra)}",
            )

    # ---- optional scope exceptions (context-aware scanner) ----
    scope_path = registry_dir / "scope_exceptions.tsv"
    scope_rows = _iter_tsv_rows(scope_path)
    seen_scope_pairs: set[tuple[str, str]] = set()
    bad_aliases = {b for b in forbidden_or_deprecated}
    for r in scope_rows:
        if len(r.fields) != 3:
            _fail(
                r.path,
                r.lineno,
                f"expected 3 columns: term, allowed_context, reason (got {len(r.fields)})",
            )
        term, context, reason = r.fields
        if not term.strip() or not context.strip() or not reason.strip():
            _fail(
                r.path, r.lineno, "term, allowed_context and reason must be non-empty"
            )
        if term not in bad_aliases:
            _fail(
                r.path,
                r.lineno,
                f"scope exception term {term!r} is not a forbidden/deprecated alias",
            )
        if term.lower() not in context.lower():
            _fail(
                r.path,
                r.lineno,
                f"allowed_context {context!r} does not contain the bad term {term!r}",
            )
        pair = (term.lower(), context.lower())
        if pair in seen_scope_pairs:
            _fail(r.path, r.lineno, f"duplicate scope exception {pair!r}")
        seen_scope_pairs.add(pair)

    # ---- bridge check: forbidden/deprecated shouldn't leak into IME allowlists ----
    allow_zh = load_simple_list(terms_dir / "allowlist_zh.txt")
    allow_en = load_simple_list(terms_dir / "allowlist_en.txt")
    forbidden_lower = {t.lower() for t in forbidden_or_deprecated}
    allow_lower_to_orig: dict[str, str] = {}
    for t in allow_zh | allow_en:
        low = t.lower()
        if low not in allow_lower_to_orig:
            allow_lower_to_orig[low] = t
    leaked_lower = sorted(forbidden_lower & set(allow_lower_to_orig))
    leaked = [allow_lower_to_orig[lk] for lk in leaked_lower]
    if leaked:
        preview = "\n".join(f"- {t!r}" for t in leaked[:20])
        more = "" if len(leaked) <= 20 else f"\n... and {len(leaked) - 20} more"
        raise SystemExit(
            "registry validation failed: forbidden/deprecated aliases must not appear in IME allowlists\n"
            f"offending terms:\n{preview}{more}"
        )

    # ---- strict row-shape gate (T4973 T0.9) ----
    # Runs after the semantic checks above on purpose: historical failure
    # precedence is preserved (e.g. the forbidden/deprecated allowlist leak check
    # still fires first for a registry that is both leaky and malformed), while
    # no row can pass on its shape: any deviation from the canonical column
    # counts -- the malformed rows that used to slip through silently -- fails.
    for r in concepts_rows:
        if len(r.fields) != _CONCEPT_COLUMN_COUNT:
            _fail(
                r.path,
                r.lineno,
                "expected 8 columns: concept_id, category, preferred_zh, preferred_en, "
                "preferred_abbr, status, notes, source",
            )
        if r.fields[1] not in _ALLOWED_CATEGORIES:
            _fail(r.path, r.lineno, f"invalid category {r.fields[1]!r}")

    for r in evidence_rows:
        if len(r.fields) != _EVIDENCE_COLUMN_COUNT:
            _fail(
                r.path,
                r.lineno,
                "expected 5 columns: concept_id, source, quote, added_by, added_at",
            )

    summary = (
        f"registry OK: "
        f"{len(concept_ids)} concepts, {len(alias_to_concept)} aliases, {len(evidence_rows)} evidence rows"
    )
    if definitions_count:
        summary += f", {definitions_count} definitions"
    print(summary)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate terminology registry tables under terms/registry/*.tsv"
    )
    parser.add_argument(
        "--terms-dir",
        default="terms",
        help="Directory containing allowlists and registry/",
    )
    args = parser.parse_args()

    validate_registry(Path(args.terms_dir))


if __name__ == "__main__":
    main()
