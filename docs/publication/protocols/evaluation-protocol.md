# Evaluation Protocol

Version 0.1 (2026-11-04). No numbers exist yet. This file defines what will be measured
and how, so results cannot be reverse-engineered into a favourable design.

## 1. Tasks

| ID | Task | Track | Depends on |
|---|---|---|---|
| T1 | Term-equivalence judgement (zh↔en, alias↔preferred) | A | gold Unit A |
| T2 | Terminology canonicalisation in running text | A | gold Unit A |
| T3 | Forbidden/deprecated term detection | A | gold Unit A |
| T4 | Definition validity and source support | A | gold Unit B |
| T5 | Entity linking: surface form → KG node | B | gold Unit A Q3 + KG integration |
| T6 | KG retrieval with and without terminology expansion | B | T5 + benchmark queries |

Paper A reports T1–T4. Paper B reports T5–T6. T5/T6 must not be reported until the
`fusion-terms → fusion-kg-mcp` interface exists and is reproducible.

## 2. Baselines

| ID | Baseline | Purpose |
|---|---|---|
| B0 | No resource (model/rule does it unaided) | lower bound |
| B1 | Raw source glossary only (IAEA or ITER or GB/T, no merging) | "why not just use the original" |
| B2 | `fusion-terms` preferred terms only | isolates the value of aliases |
| B3 | `fusion-terms` full registry (preferred + alias + deprecated + forbidden) | full system |
| B4 | LLM zero-shot term extraction/translation | contemporary comparison, reported with model + prompt + date |

B4 is optional and must be reported with the exact model identifier, prompt, temperature
and access date. It may not be the only baseline.

Ablation is B2 vs B3. If B3 does not beat B2, the typed alias/forbidden layer has no
measured value and the paper must say so rather than hide it.

## 3. Metrics

| Task | Primary | Secondary |
|---|---|---|
| T1 | accuracy, macro-F1 over {equivalent, partial, not} | κ vs adjudicated gold |
| T2 | precision, recall, F1 of canonicalisation | exact-match rate |
| T3 | precision, recall, F1 | false positives per 1,000 tokens |
| T4 | accuracy of {accurate, acceptable, wrong} | share of judgments blocked by missing quote |
| T5 | accuracy, macro-F1 | alias-merge accuracy; unresolved rate |
| T6 | Recall@5, Recall@10, nDCG@10, MRR | delta vs B0/B1 |

All primary metrics report `n`, point estimate and **95% bootstrap CI** (1,000 resamples,
item-level resampling). No bare point estimates.

## 4. Splits and leakage

- Test items come from `evaluation/gold/v1`, produced by the sampling in
  `gold-set-protocol.md` §1.
- No test item may appear in any build input. Enforce with a set-hash check between the
  frozen registry and the gold item table.
- Report the overlap count explicitly, even if zero.
- If leakage cannot be eliminated, downgrade every claim to "in-domain evaluation".

## 5. Analysis rules

1. Pre-register the primary metric per task before running (this file is the register).
2. Report per-stratum results; a pooled average hides the corpus stratum.
3. Report failures: items where the registry has no entry, where the source is
   pointer-only, and where annotators said `undecidable`.
4. Do not tune thresholds on the test set.
5. Any post-hoc analysis is labelled exploratory.

## 6. Reproducibility package

```
evaluation/
├── protocol.md              frozen copy
├── gold/v1/*               items + annotations + adjudication
├── baselines/              one script per baseline, no hidden state
├── results/                raw predictions (item_id, prediction), then metrics
└── run_all.sh              regenerates every table from the frozen snapshot
```

A reviewer must be able to go from `git checkout <freeze-tag>` to every table in the
paper with one command.

## 7. What would make this unpublishable

Named in advance so the decision is not made under pressure:

- κ < 0.67 on the main construct with no redesign;
- gold set produced by the authors alone after the registry was finalised;
- evaluation on items that were used to build the registry, reported as generalisation;
- no baseline, or only an LLM baseline;
- metrics reported without `n` and CI;
- any claim from `05-claims-register.md` with status `BLOCKED`.
