# Claims Register

Every quantitative or evaluative statement allowed in a manuscript must appear here.
Status legend: `OK` = supportable now · `PENDING` = supportable after a named task ·
`BLOCKED` = must not appear in prose.

Snapshot reference: `data/freeze-baseline-2026-11-04.json` (pre-freeze, orientation only).

| ID | Claim | Metric definition | Artifact / command | Status | Allowed wording | Forbidden wording |
|---|---|---|---|---|---|---|
| C01 | Registry scale | 3,076 concepts; 10,249 unique (surface form, concept) pairs; 6,152 definitions; 3,203 evidence rows | `terms/registry/*.tsv`; audit command | PENDING (needs freeze) | "contains 3,076 concepts and 10,249 unique term–concept pairs" | "10,269 aliases" without noting de-duplication |
| C02 | Referential integrity | 0 orphan rows across 4 tables; every concept has ≥1 alias, definition, evidence row | `pipeline.validate_registry` | OK | "referentially consistent" | "validated" implying semantic correctness |
| C03 | Bilingual completeness | 3,057/3,076 concepts have non-empty `preferred_zh` (99.4%) | audit | PENDING | "99.4% of concepts carry a Chinese preferred term (19 lack one)" | "fully bilingual" |
| C04 | Terminology typing | 5,451 preferred / 2,670 alias / 1,554 forbidden / 594 deprecated | audit | PENDING | report the distribution | "curated negative lexicon validated by experts" |
| C05 | Evidence presence | 100% of concepts have ≥1 evidence row | audit | OK | "every concept has an evidence record" | "every term is evidence-backed" |
| C06 | Quote completeness | 2,163/3,203 (67.5%) rows contain a verbatim quote | audit | PENDING | "67.5% of evidence records include a verbatim quote; the rest are pointer-only" | "all entries are quote-verified" |
| C07 | Provenance composition | 46.8% external URL evidence, 52.0% internal labels, 1.2% other | audit | PENDING | report the split explicitly | "derived from authoritative sources" |
| C08 | Definition provenance | 26.2% verbatim from named glossaries; 39.2% `internal:dict-improvements`; 21.6% corpus | audit | PENDING | report the split | "definitions are taken from IAEA/GB/T/ITER" |
| C09 | Reproducibility | registry → artifacts reproducible from a clean checkout; deterministic exports | `pytest tests/test_determinism_pipeline.py` + release manifest | OK (pipeline only) | "the registry-to-artifact pipeline is reproducible" | "the resource is fully reproducible" (source acquisition is not) |
| C10 | IME export completeness | 98.54% = share of `preferred_zh` present in the built IME wordlist | historical build report | BLOCKED as stated | "the IME export covers 98.54% of registry preferred Chinese terms" | "98.54% coverage" · "98.54% recall" · "98.54% accuracy" |
| C11 | Terminology drives the KG | no code-level integration found in `fusion-kg-mcp` (0 hits for `fusion-terms`, `terminology`, `query_expansions`) | grep, 2026-11-04 | BLOCKED (negative) | "is designed to support entity normalisation" | "drives the knowledge graph" · "has been used to build the KG" |
| C12 | Licence status | code MIT; data rights unverified for all third-party classes | `LICENSE`, `02-license-matrix.md` | OK as a limitation | "third-party definitions are withheld pending rights clearance" | "openly licensed dataset" · "MIT-licensed data" |
| C13 | Test status | 207 tests pass (191 pre-existing + 16 new for the audit/sampler) | `pytest -o addopts="" -q` | OK | "207 automated tests pass" | "fully tested" |
| C14 | Expert validation | none performed | — | BLOCKED | "has not yet been validated by external experts" | "expert-validated" · "manually verified by domain experts" |
| C15 | Downstream benefit | no experiment performed | — | BLOCKED | "evaluation is planned (see protocol)" | any improvement number |

## Rules

1. A `BLOCKED` claim appearing in a draft is a release-stopper, not a style issue.
2. `PENDING` claims require the freeze snapshot; until then use rounded orientation
   values only in internal notes.
3. Any new number generated during evaluation must be registered here before it enters
   prose, including negative results.
4. Confidence intervals and `n` are part of the claim, not optional decoration.
