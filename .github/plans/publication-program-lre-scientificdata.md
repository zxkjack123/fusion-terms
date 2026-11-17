# Plan — Publication Programme for `fusion-terms` (LRE → Scientific Data)

Status: ACTIVE, Phase 0/1 complete on 2026-11-04, execution limited by a dirty worktree.
Owner decision: dual-track with shared foundation.

## Context

`fusion-terms` is a versioned bilingual terminology registry (3,076 concepts, 10,249
unique term–concept pairs, 6,152 definitions, 3,203 evidence rows) with a deterministic
registry→artifact pipeline. It is **not** yet: pip-installable, externally evaluated,
licence-cleared for third-party text, or integrated with the knowledge-graph project
(`/home/gw/opt/fusion-kg-mcp`).

Chosen route: Paper A (resource + evaluation) → Language Resources and Evaluation;
Paper B (data product) → Scientific Data after a real terms→KG interface exists.

## Phase 0 — Baseline and freeze (DONE except freeze)

| Task | Artifact | Acceptance |
|---|---|---|
| 0.1 Measure registry baseline | `docs/publication/data/freeze-baseline-2026-11-04.json` | counts recomputable from `terms/registry/*.tsv` |
| 0.2 Document freeze procedure | `docs/publication/00-freeze-procedure.md` | preconditions + steps explicit |
| 0.3 Claims register | `docs/publication/05-claims-register.md` | every claim has allowed + forbidden wording |
| 0.4 Freeze the snapshot | tag `paper-lre-<date>` | **BLOCKED: working tree dirty** |

Blocker: `terms/registry/aliases.tsv`, `artifacts/terminology_substitutions.tsv`,
`artifacts/translation_dict.json` modified by a concurrent session; three untracked
paths present. Do not commit over another session's work.

## Phase 1 — Provenance and licence (DONE as documentation, OPEN as decisions)

| Task | Artifact | Acceptance |
|---|---|---|
| 1.1 Provenance audit | `01-provenance-audit.md` | per-class counts + cited command |
| 1.2 Licence matrix | `02-license-matrix.md` | every source class has a policy |
| 1.3 Export policy | `04-publication-export-policy.md` | Tier 0–4 model, hash scheme |
| 1.4 Schema codebook | `03-dataset-schema.md` | 4 tables documented + missing fields listed |
| 1.5 Human rights decisions | matrix §2 | **OPEN — requires a human, not an agent** |

Open questions that block submission: what is `internal:dict-improvements`; what corpus;
whether GB/T term lists may be republished.

## Phase 2 — Gold set pilot (NEXT)

| Task | Deliverable | Acceptance |
|---|---|---|
| 2.1 Implement `scripts/paper_audit.py` | JSON + markdown audit | reproduces every number in `01` |
| 2.2 Implement `scripts/sample_gold.py` | `evaluation/gold/sampling_manifest.tsv` | stratified, seeded, hash-traceable |
| 2.3 Build 40-item pilot | `evaluation/gold/pilot/items.tsv` | derivable from snapshot |
| 2.4 Recruit annotators | A, B (authors) + C (non-author) | C confirmed ≠ author |
| 2.5 Pilot annotation + κ | `annotations_*.tsv`, adjudication | per-question κ reported |
| 2.6 Guideline revision | `gold-set-protocol.md` v0.2 | threshold rule applied |

Gate: κ ≥ 0.67 per construct before scaling to 400 items.

## Phase 3 — Main evaluation

| Task | Deliverable | Acceptance |
|---|---|---|
| 3.1 Main gold set (400) | `evaluation/gold/v1/` | same contract as pilot |
| 3.2 Baselines B0–B3 (+B4 optional) | `evaluation/baselines/*.py` | one command per baseline |
| 3.3 Run + metrics with CI | `evaluation/results/` | bootstrap CI, n reported |
| 3.4 Ablation B2 vs B3 | results table | reported even if null/negative |
| 3.5 `run_all.sh` | root of `evaluation/` | regenerates all tables |

## Phase 4 — Paper A

| Task | Owner |
|---|---|
| Draft manuscript from frozen snapshot | academic-writer |
| Statistics review | data-analyst |
| Independent hostile review | paper-reviewer, innovation-reviewer |
| De-AI + format compliance | de-ai-fier, format-engineer |
| Claims cross-check | doublecheck |

## Phase 5 — Paper B prerequisites

| Task | Acceptance |
|---|---|
| 5.1 `fusion-terms → fusion-kg-mcp` canonicalisation interface | merged, deterministic, tested |
| 5.2 Entity-link gold set (≥300) | human labels, κ reported |
| 5.3 KG retrieval benchmark | baseline + Recall@K + nDCG with CI |
| 5.4 Versioned public release + DOI | Zenodo/Figshare, schema, data card, manifest |
| 5.5 Licence clearance for released tiers | matrix fully decided |

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Concurrent sessions editing the registry | cannot freeze | coordinate; freeze on a quiet tree |
| Rights unclear for 39.2% of definitions | Scientific Data blocked | pointer-only release; escalate to human |
| No non-author annotator after all | evaluation not credible | do not submit; downgrade to data note |
| Gold set drawn from build inputs | leakage | held-out source or 10% exclusion |
| Scope creep to KG before Paper A | neither paper lands | Paper A first, hard gate |

## Non-negotiables

1. No `BLOCKED` claim in prose.
2. No AI labels presented as expert labels.
3. No "98.54% coverage".
4. No claim of KG integration until merged.
5. No redistribution of unverified third-party text.
