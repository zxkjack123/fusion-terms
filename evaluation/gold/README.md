# Gold Set Directory

Protocol: `docs/publication/protocols/gold-set-protocol.md`

## Current state

**Not started.** No items, no annotations. Do not create placeholder rows — an empty
directory is the honest representation of "no human labels exist yet".

## Planned contents

```
gold/
├── sampling_manifest.tsv     item_id, stratum, source_table, row_hash, seed
├── pilot/
│   ├── items.tsv
│   ├── annotations_A.tsv
│   ├── annotations_B.tsv
│   ├── annotations_C.tsv     non-author annotator
│   └── adjudication.tsv
└── v1/                       main set, same structure
```

## Column contract for `items.tsv`

| Column | Meaning |
|---|---|
| `item_id` | stable id, `G-<stratum>-<nnnn>` |
| `unit` | `A_term_pair` or `B_definition` |
| `concept_id` | FK into frozen `concepts.tsv` |
| `form_a`, `lang_a` | first surface form |
| `form_b`, `lang_b` | second surface form (Unit A) |
| `definition` | text for Unit B, or empty |
| `source_class` | provenance class used for stratification |
| `stratum` | sampling stratum label |
| `row_hash` | sha256 of the source row, for traceability |

## Annotation sheet contract

`annotations_<X>.tsv`: `item_id`, `q1_equivalence`, `q2_form_status`, `q3_same_entity`,
`q4_definition_accuracy`, `q5_source_support`, `confidence` (1–3), `note`.
Blank cells are allowed where the question does not apply to the unit.

## Guard

`gold/` must contain **zero** AI-generated labels. Any model-assisted pre-annotation
belongs in `../results/ai_prelabels/` and must be disclosed.
