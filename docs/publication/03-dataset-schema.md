# Dataset Schema (Codebook)

Derived from the header comments in `terms/registry/*.tsv` plus observed value domains
(2026-11-04 audit). This is the description that goes into the data descriptor.

## 1. `concepts.tsv` — 8 columns

| Column | Type | Domain / notes |
|---|---|---|
| `concept_id` | string, PK | lowercase-hyphen slug, e.g. `neutral-beam-injection`; stable |
| `category` | enum | observed: `concept` (1,746), `nuclear-fusion` (348), `metric` (266), `method` (239), `device` (118), `code` (108), `system` (103), `material` (50), `diagnostic` (34), `company` (25), `organization` (18), `doc` (6), `limit` (6), `effect` (4), `facility` (3) |
| `preferred_zh` | string | 19 empty |
| `preferred_en` | string | none empty |
| `preferred_abbr` | string | often empty |
| `status` | enum | all 3,076 are `active`; the enum is currently unexercised |
| `notes` | free text | |
| `source` | enum | `corpus` 1,872 · `IAEA-safety-glossary` 787 · `GB/T-4960.9` 340 · `ITER-glossary` 77 |

Issue for the paper: `category` mixes ontological type (`device`, `material`) with
document type (`doc`) and organisation type (`company`). Either defend this as a
pragmatic facet or clean it before freezing.

## 2. `aliases.tsv` — 4 or 5 columns

| Column | Type | Domain |
|---|---|---|
| `alias` | string | surface form |
| `concept_id` | FK → concepts | 0 orphans |
| `lang` | enum | `zh` 5,097 · `en` 4,756 · `abbr` 386 · `mixed` 28 · `unknown` 2 |
| `kind` | enum | `preferred` 5,451 · `alias` 2,670 · `forbidden` 1,554 · `deprecated` 594 |
| `comment` | optional | present on 1,214 rows |

Semantics that must be defined in the paper:
- `preferred` — the canonical form for that language
- `alias` — acceptable variant
- `deprecated` — valid historically, superseded
- `forbidden` — should be flagged when used (translation/QA negative lexicon)

Duplicate `(alias, concept_id)` pairs: 20. Confirm whether any conflict on `kind`.

## 3. `definitions.tsv` — 4 columns

| Column | Type | Domain |
|---|---|---|
| `concept_id` | FK | 0 orphans; every concept has exactly 1 `en` + 1 `zh` |
| `lang` | enum | `en`, `zh` |
| `definition` | text | free text |
| `source` | string | `internal:dict-improvements` 2,411 · `corpus` 1,329 · `IAEA-safety-glossary` 858 · `translated:IAEA-safety-glossary` 705 · `GB/T-4960.9` 617 · `ITER-glossary` 144 · `translated:ITER-glossary` 42 · URL-keyed 46 |

## 4. `evidence.tsv` — 5 columns

| Column | Type | Domain |
|---|---|---|
| `concept_id` | FK | 0 orphans |
| `source` | URI or `internal:*` label | see `01-provenance-audit.md` §2 |
| `quote` | text | **empty on 1,040 / 3,203 rows (32.5%)** |
| `added_by` | string | |
| `added_at` | ISO date | |

## 5. Derived artifacts (not in the registry, but produced by the pipeline)

| Artifact | Consumer | Note |
|---|---|---|
| Rime dictionary YAML | input method | completeness metric historically mis-labelled as "coverage" |
| Vale substitution rules | style/QA checking | |
| Translation dictionary | MT pre/post-processing | |
| Query expansion map | retrieval | |
| Tag rules | document tagging | |

## 6. Missing fields for a data descriptor

To satisfy Scientific Data, the schema needs at least:

- `source_id` → resolvable pointer table (URL, access date, version, hash)
- `redistributable` ∈ {yes, no, pointer_only}
- `provenance_class` ∈ {authoritative_glossary, translated, corpus_mined, author_written, model_assisted}
- `review_status` ∈ {unreviewed, single_reviewer, adjudicated}
- `confidence` or `review_note` where the source is not authoritative
- `supersedes` / `superseded_by` for deprecated terms
