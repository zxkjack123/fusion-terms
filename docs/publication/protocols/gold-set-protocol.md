# Gold-Set Annotation Protocol

Applies to both tracks. One annotation pass produces labels usable for Paper A
(terminology equivalence) and Paper B (entity identity in the KG).

Owner confirmed 2026-11-04: at least one annotator will **not** be an author of the
resource. That annotator's labels are the ones that make the evaluation credible.

## 1. Sampling frame

| Stratum | Population | Pilot | Main |
|---|---:|---:|---:|
| preferred zh/en pairs, authoritative source | 787+340+77 | 10 | 80 |
| preferred pairs, corpus-sourced | 1,872 | 12 | 100 |
| `alias` kind | 2,670 | 6 | 60 |
| `deprecated` kind | 594 | 4 | 40 |
| `forbidden` kind | 1,554 | 8 | 80 |
| ambiguous / low-evidence items | — | 0 | 40 |

Sampling must be **stratified random with a recorded seed**, not hand-picked. Hand-picked
examples belong in a separate "illustrative cases" table and may not be used for metrics.

Pilot n = 40; main n = 400 (target 300–500).

## 2. Units

### Unit A — term pair
Given `(concept_id, surface_form_a, lang_a, surface_form_b, lang_b)`:
- Q1: do A and B denote the same concept? `yes` / `partial` / `no` / `undecidable`
- Q2: is A an acceptable form in its language? `preferred` / `acceptable` / `deprecated` / `forbidden` / `unjudgeable`
- Q3 (Paper B): should both forms resolve to the same graph entity? `yes` / `no` / `undecidable`

### Unit B — definition validity
Given `(concept_id, lang, definition, cited source class)`:
- Q4: is the definition accurate for this concept? `accurate` / `acceptable_with_issue` / `wrong` / `unjudgeable`
- Q5: is the definition supported by the cited source? `supported` / `plausible_but_unverifiable` / `contradicted` / `no_quote_available`

Q5 is where the 32.5% pointer-only evidence becomes measurable rather than rhetorical.

## 3. Annotation procedure

1. Annotators receive items in randomised order with the stratification label hidden.
2. Source attribution is shown only for Unit B (needed for Q5).
3. Independent annotation first; no discussion before both sheets are submitted.
4. Adjudication meeting resolves disagreements; a third person breaks ties.
5. Every adjudicated change is logged with a one-line rationale.

## 4. Agreement

Report per question, not pooled:

- Cohen's κ for two annotators; Krippendorff's α if a third is added
- raw agreement
- per-stratum agreement (the corpus stratum is expected to be worse — report it)
- number of `undecidable` judgements

Interpretation thresholds (pre-declared, so they cannot be chosen after seeing results):

| κ | Action |
|---|---|
| ≥ 0.80 | proceed to main set |
| 0.67–0.80 | revise guideline, re-run pilot on 20 fresh items |
| < 0.67 | the construct is under-specified; do not build the main set |

## 5. Leakage control

The gold set must not be drawn from items that were used to *create* the registry, and
annotators must not see the registry's own label while judging.

For source-based items this is hard: IAEA/ITER/GB/T entries are both build input and
likely test input. Mitigations, in order of preference:

1. **Held-out source**: reserve one glossary entirely for testing and exclude it from
   construction. Requires a source the registry does not currently consume.
2. **Held-out subset**: for a consumed source, exclude a random 10% of entries from the
   build and use them as the test set; document the exclusion.
3. **Corpus-only test set**: draw from post-freeze publications and reports.
4. If none is possible, the paper must state that evaluation is **in-domain and not
   leakage-controlled**, and drop any "generalises to unseen terminology" claim.

Option 2 is the minimum acceptable for Paper A. Option 1 is required for Paper B.

## 6. File layout

```
evaluation/gold/
├── protocol.md                  (this file, copied at freeze time)
├── sampling_manifest.tsv        item_id, stratum, source_table, row_hash, seed
├── pilot/
│   ├── items.tsv                item_id, unit, payload fields
│   ├── annotations_A.tsv
│   ├── annotations_B.tsv
│   ├── annotations_C.tsv        (non-author annotator)
│   └── adjudication.tsv
└── v1/
    └── (same structure, main set)
```

`items.tsv` must be derivable from the frozen snapshot by `item_id`, never hand-edited.

## 7. Ethical / practical notes

- Annotators are acknowledged by name unless they decline.
- Time budget: ~20 items/hour for Unit A, ~12/hour for Unit B with source checking.
- Pilot: ~2 h per annotator. Main set (400): ~20 h per annotator — plan resourcing
  before promising a submission date.
