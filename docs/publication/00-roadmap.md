# Dual-Track Publication Roadmap

Established 2026-11-04. Supersedes informal discussion; this is the operative plan.

## 1. Why two tracks

`fusion-terms` alone is a **terminology resource with strong engineering hygiene** but
without external validation. That is publishable as a resource article, not as a
high-impact data product. `fusion-kg-mcp` alone is a **retrieval service over a large
graph** without expert-validated ground truth. Neither, as currently scoped, clears a
high-bar venue on its own.

The union — terminology registry as the canonicalisation layer for a versioned fusion
knowledge graph — is a genuine data product. That union is the Scientific Data track.
The registry's own construction and evaluation method is the LRE track.

## 2. Paper A — near-term (LRE)

**Working title.** A provenance-aware bilingual terminology registry for fusion and
nuclear engineering: construction, auditing and evaluation.

**Contribution claims (only after evaluation completes):**

1. A four-table resource model that keeps concepts, surface forms, definitions and
   evidence as separately auditable entities with typed terminology status.
2. A reproducible registry→artifact pipeline with release-time verification.
3. A leakage-controlled evaluation with human adjudication against source glossaries
   and non-specialised baselines.

**Required evidence before submission:**

- frozen snapshot (§`00-freeze-procedure.md`)
- licence matrix complete for every source class
- gold set ≥300 items, ≥2 annotators, one of whom is not an author
- inter-annotator agreement reported and adjudication documented
- at least three baselines, at least one downstream task
- claims register with zero `BLOCKED` rows referenced in prose

**Explicit non-claims:** no KG performance claim, no "state of the art", no
"expert-validated" for the bulk of the registry.

## 3. Paper B — long-term (Scientific Data)

**Working title.** A versioned terminology-to-knowledge-graph resource for fusion and
nuclear engineering.

**Additional requirements beyond Paper A:**

1. A *real* deterministic interface `fusion-terms → fusion-kg-mcp` that is actually
   consumed at graph build or entity-merge time. As of 2026-11-04 there is **no**
   code-level integration (see claim `C11`).
2. A versioned, DOI-issued public release with schema, data card, SHA256 manifest and
   tiered licence.
3. Human gold entity/relation judgements (≥300) with reported agreement.
4. KG-level metrics: entity-linking accuracy, alias-merge accuracy, retrieval
   Recall@K / nDCG against a documented baseline.
5. FAIR statement and long-term preservation plan.

**Do not** write "the terminology registry drives the knowledge graph" until item 1
is merged and reproducible from a clean checkout.

## 4. `Terminology` journal — fallback only

Topical fit is high for concept systems and terminology governance; evaluation-system
fit for an engineering faculty is weak (arts/humanities category, low JIF). Use only if
Paper A pivots to a terminology-theory framing.

## 5. Shared foundation (one investment, two papers)

```
terms/registry/*.tsv
   ├── freeze + provenance audit + licence matrix        (both papers)
   ├── human gold set (same items serve both)            (both papers)
   │      ├── pair-equivalence labels  → Paper A
   │      └── entity-identity labels   → Paper B
   └── evaluation protocol (shared metrics vocabulary)
```

Design the annotation item so a single judgement answers both questions:

> "Do these two surface forms denote the same concept, and should they resolve to the
> same graph entity?"

Labels: `equivalent` / `partially_equivalent` / `not_equivalent` / `undecidable`,
plus a `merge_with_kg_entity` boolean and a `rationale` free-text field.

## 6. Sequencing

| Phase | Content | Gate |
|---|---|---|
| 0 | Freeze procedure, measured baseline, claims register | Snapshot reproducible |
| 1 | Licence/provenance audit | Every source class has a decision |
| 2 | Gold-set protocol + pilot (40 items) | κ reported, guideline revised |
| 3 | Main gold set (300–500) | Agreement above threshold |
| 4 | Baselines + downstream task | All numbers reproducible |
| 5 | Paper A drafting (delegate to academic-writer) | Claims register clean |
| 6 | terms→KG integration, release, DOI | Integration merged |
| 7 | Paper B drafting | Data product public |

## 7. Roles

- Orchestration, audit, protocol design: fusion-deep-research
- Code (audit scripts, samplers, release gate): dev-orchestrator
- Manuscript prose: academic-writer
- Independent pre-submission review: paper-reviewer / innovation-reviewer
- Statistics: data-analyst
- Figures: figure-analyst
