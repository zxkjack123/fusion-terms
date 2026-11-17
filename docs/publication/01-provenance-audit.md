# Provenance Audit — Measured 2026-11-04

Scope: `terms/registry/{concepts,aliases,definitions,evidence}.tsv`, measured 2026-11-04 at
`6c051ed` and **re-verified 2026-11-05 at `1d2dfc1`** (all values and file hashes identical
after commit `5013321`). All figures produced by `scripts/paper_audit.py`.
**These numbers become citable only when a `paper-*` tag is created.**

## 1. Volume

| Table | Raw rows | Unique entities | Note |
|---|---:|---:|---|
| `concepts.tsv` | 3,076 | 3,076 | unique `concept_id`; 0 duplicates |
| `aliases.tsv` | 10,269 | 10,249 | 20 duplicate `(alias, concept_id)` pairs |
| `definitions.tsv` | 6,152 | 6,152 | 3,076 English + 3,076 Chinese |
| `evidence.tsv` | 3,203 | — | one row per (concept, source) citation |

Reporting rule: **never** quote the alias row count as "number of aliases". Use
`10,249 unique surface-form-to-concept pairs` or state both numbers.

## 2. Composition by source class

### Concepts (n = 3,076)

| `source` | count | share |
|---|---:|---:|
| `corpus` | 1,872 | 60.9% |
| `IAEA-safety-glossary` | 787 | 25.6% |
| `GB/T-4960.9` | 340 | 11.1% |
| `ITER-glossary` | 77 | 2.5% |

**Implication:** the majority of concept entries originate from corpus mining, not from
an authoritative glossary. The resource cannot be described as "derived from IAEA/GB/T".

### Definitions (n = 6,152)

| `source` | count | share |
|---|---:|---:|
| `internal:dict-improvements` | 2,411 | 39.2% |
| `corpus` | 1,329 | 21.6% |
| `IAEA-safety-glossary` | 858 | 13.9% |
| `translated:IAEA-safety-glossary` | 705 | 11.5% |
| `GB/T-4960.9` | 617 | 10.0% |
| `ITER-glossary` | 144 | 2.3% |
| `translated:ITER-glossary` | 42 | 0.7% |
| URL-keyed (Oxford, ITER pages) | 46 | 0.7% |

Only **26.2%** of definitions come verbatim from a named authoritative glossary
(IAEA + GB/T + ITER). 39.2% carry an opaque `internal:` provenance label. **The
provenance of `internal:dict-improvements` must be resolved before any claim of
authoritative backing.**

### Evidence (n = 3,203)

| class | count | share |
|---|---:|---:|
| `internal:*` | 1,665 | 52.0% |
| `http(s)` | 1,499 | 46.8% |
| other / blank | 39 | 1.2% |

Top external sources: IAEA PUB1830 (782), GB/T portal (372), ITER glossary (78).
Top internal labels: `internal:dict-improvements` (427), `internal:fusion-terms:domain-expansion` (145),
`internal:registry-gap-review:*` (≈152 across batches).

## 3. Evidence quality

**1,040 of 3,203 evidence rows (32.5%) have an empty `quote` field.** A row exists, but
it does not contain the supporting text.

Therefore the defensible statement is:

> Every concept has at least one evidence record; 67.5% of records include a verbatim
> quote, 32.5% are pointer-only.

Not defensible: "every term is fully evidence-backed", "all entries are quote-verified".

## 4. Structural integrity (all pass)

| Check | Result |
|---|---|
| alias → missing concept | 0 |
| definition → missing concept | 0 |
| evidence → missing concept | 0 |
| concepts with no alias | 0 |
| concepts with no definition | 0 |
| concepts with no evidence | 0 |
| concepts with empty `preferred_zh` | **19** |
| concepts with empty `preferred_en` | 0 |

The 19 empty Chinese preferred terms must be disclosed in any bilingual-coverage claim.

## 5. Alias typing

| `kind` | count |
|---|---:|
| `preferred` | 5,451 |
| `alias` | 2,670 |
| `forbidden` | 1,554 |
| `deprecated` | 594 |

| `lang` | count |
|---|---:|
| `zh` | 5,097 |
| `en` | 4,756 |
| `abbr` | 386 |
| `mixed` | 28 |
| `unknown` | 2 |

The `forbidden` and `deprecated` classes (2,148 rows, 20.9%) are the asset that most
distinguishes this registry from a plain glossary. They are also the least externally
validated — prioritise them in the gold set.

## 6. Reproduce

```bash
cd /home/gw/opt/fusion-terms
python3 scripts/paper_audit.py --out-json docs/publication/data/audit.json --out-md /tmp/audit.md
```

The script reproduces every count, distribution and derived rate in this document.
`--strict` exits non-zero on any referential-integrity failure or missing table.

## 7. Open questions for the authors

1. What exactly is `internal:dict-improvements`, and is it derived from a copyrighted
   dictionary? This determines whether 39.2% of definitions can be published.
2. Are `corpus`-sourced definitions paraphrases, extracts, or machine-generated?
3. Are the 19 empty `preferred_zh` entries intentional (concept-only nodes) or defects?
4. Do the 20 duplicate alias pairs represent conflicts (different `kind` for the same
   surface form) or harmless repetition?
