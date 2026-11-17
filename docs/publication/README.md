# Publication Programme — `fusion-terms`

Status: **Phase 0/1 — foundation only. No manuscript drafting.**
Established: 2026-11-04
Owner decision: dual-track (near-term LRE, long-term Scientific Data) with one shared evidence base.

## Target journals

| Track | Journal | Article type | Horizon |
|---|---|---|---|
| Near-term | Language Resources and Evaluation (Springer) | Resource / evaluation article | First submission candidate |
| Long-term | Scientific Data (Nature Portfolio) | Data Descriptor | After terms→KG data product is real |

`Terminology` (John Benjamins) is a **fallback only** — best topical fit for terminology
theory, weakest fit for engineering research evaluation. See `00-roadmap.md` §4.

## Documents

| File | Purpose |
|---|---|
| `00-roadmap.md` | Dual-track strategy, scope, division of labour between the two papers |
| `00-freeze-procedure.md` | How a submission snapshot is frozen and audited |
| `01-provenance-audit.md` | Measured provenance composition of the registry (2026-11-04) |
| `02-license-matrix.md` | Per-source redistribution status and export policy |
| `03-dataset-schema.md` | Field-level codebook for the four registry tables |
| `04-publication-export-policy.md` | What may be published, withheld, or pointer-only |
| `05-claims-register.md` | Claim → artifact → command ledger with allowed wording |
| `protocols/gold-set-protocol.md` | Human annotation protocol (pilot + main set) |
| `protocols/evaluation-protocol.md` | Baselines, tasks, metrics, leakage control |
| `data/freeze-baseline-*.json` | Machine-readable measured snapshot |

Related directories: `evaluation/` (gold sets, baselines, results), `.github/plans/`.

## Hard rules for this programme

1. Every number in a manuscript must resolve to a row in `05-claims-register.md`.
2. A claim whose status is `BLOCKED` may not appear in prose in any form.
3. Third-party definition text is not redistributed until its rights status is
   `CLEARED` in `02-license-matrix.md`.
4. Gold-standard labels must come from humans who are not the resource authors.
   AI-produced labels are never reported as expert labels.
5. `98.54%` (IME build completeness) must never be written as coverage, recall,
   or accuracy. See claim `C10`.
