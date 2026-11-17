# Publication Export Policy

Owner decision (2026-11-04): if third-party text cannot be confirmed redistributable,
publish **terms + source pointer + hash**, and withhold verbatim definitions.

## 1. Three packages

### P1 — Manuscript supplementary (review-time)

| Content | Include |
|---|---|
| Registry tables with Tier 1 fields | yes (concepts, aliases) |
| Definitions, author-originated only | yes, with `provenance_class = author_written` |
| Definitions, third-party or unresolved | **no** |
| Source pointer table | yes |
| Gold set items and labels | yes (no third-party text required) |
| Evaluation code and prompts | yes |
| Full corpus / scraped source files | **no** |

### P2 — Public release, Paper A (LRE)

Same as P1 plus a versioned archive (Zenodo/Figshare) with DOI, schema doc, data card,
SHA256 manifest, and licence split (see `02-license-matrix.md` §3).

### P3 — Public release, Paper B (Scientific Data)

P2 plus the knowledge-graph release, KG schema, entity-linking table, query benchmarks
and a documented reuse recipe.

## 2. Definition handling rules

1. A definition row is exportable only if `redistributable = yes`, which requires a
   human rights decision, not an inference from the `source` string.
2. For `pointer_only` rows publish: `concept_id`, `lang`, `source_id`, `source_url`,
   `accessed_at`, `sha256_of_source_snapshot`, and **not** the definition text.
3. For `corpus` and `internal:dict-improvements` rows, default is `review_required`
   until the authors state authorship. Do not flip them to `yes` because they are
   inconvenient — the 39.2% share is a finding, not an embarrassment.
4. Definitions that are machine-translated (`translated:*`) inherit the rights of the
   original and are never `yes` on their own.

## 3. Hash scheme

```text
source_snapshot_sha256 = sha256(raw bytes of the retrieved source document)
record_sha256          = sha256(concept_id \t lang \t definition_text)
```

Publish both. `record_sha256` lets a licensed reader verify that their copy of the
source produces the same definition the registry used, without us redistributing it.

## 4. Data card minimum content

- purpose and scope (fusion + nuclear engineering terminology)
- languages (zh, en; abbr forms)
- construction method and provenance classes with counts
- known limitations (32.5% pointer-only evidence, 19 missing zh preferred terms,
  52% internal evidence, no expert validation of the bulk)
- licence tiers and what is excluded
- intended uses and explicitly unsupported uses (not a safety standard, not a
  substitute for IAEA/GB/T, not validated for regulatory text)
- versioning and contact

## 5. Pre-submission export checklist

- [ ] grep the supplementary package for verbatim matches against IAEA/GB/T/ITER/OUP text
- [ ] confirm every `yes` row has a recorded human rights decision
- [ ] confirm the paper never says "all data are openly available"
- [ ] confirm the manuscript states which definitions are withheld and why
- [ ] confirm hashes recompute from the frozen snapshot
