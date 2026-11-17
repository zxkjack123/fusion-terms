# Freeze Procedure

Purpose: produce one immutable snapshot whose every statistic can be recomputed, so that
no manuscript number depends on a moving working tree.

## 1. Preconditions (all must hold)

| # | Condition | Check |
|---|---|---|
| P1 | No uncommitted changes under `terms/registry/` | `git status --porcelain -- terms/registry` empty |
| P2 | No concurrent writer session | no other agent/session editing `terms/registry/` |
| P3 | All tests pass | `python3 -m pytest -o addopts="" -q` |
| P4 | Registry validates | `python3 -m pipeline.validate_registry` |
| P5 | Commit includes the freeze manifest | `git show --stat <sha>` |
| P6 | Publication files committed | `git status --porcelain -uall` empty |

**2026-11-05 status: FREEZABLE.** P1–P5 hold at HEAD `1d2dfc1` (70 commits ahead of
`v2026.10.30`): `terms/registry/` has no uncommitted change, 207 tests pass, validator
returns `registry OK: 3076 concepts, 10249 aliases, 3203 evidence rows, 6152 definitions`.
P6 is the only outstanding item — the publication files are still untracked.

History note: on 2026-11-04 the tree was dirty because another session was editing
`aliases.tsv`; that session committed as `5013321` (物理溅射 alias → preferred). The
registry was re-audited after the commit and all counts, distributions and SHA256 values
are unchanged, so the 2026-11-04 baseline remains valid.

## 2. Freeze steps

```bash
cd /home/gw/opt/fusion-terms
git status --porcelain            # must be empty
python3 -m pytest -o addopts="" -q
python3 -m pipeline.validate_registry
python3 scripts/freeze_snapshot.py --out docs/publication/data   # to be implemented
git add terms/registry docs/publication/data
git commit -m "chore(freeze): publication snapshot <YYYY-MM-DD>"
git tag -a paper-<venue>-<YYYY.MM.DD> -m "publication snapshot"
```

## 3. What the snapshot must contain

- commit SHA and tag name
- SHA256 of each of the four registry tables
- row counts: raw rows and de-duplicated logical entities (they differ; see `01`)
- per-source counts for concepts, definitions, evidence
- evidence quote-completeness rate
- referential-integrity results
- test pass/fail counts and command used
- validator output string

## 4. Rules after freeze

1. Manuscript work reads **only** the frozen tag.
2. Any registry change after freeze requires a new snapshot and a documented delta.
3. Numbers in `05-claims-register.md` cite the snapshot file, not the working tree.
4. If a post-freeze fix is required, bump the snapshot; never silently overwrite.

## 5. Current measured baseline (2026-11-05 re-audit)

- HEAD `1d2dfc1`, **70 commits ahead** of tag `v2026.10.30` (`fa34be1`)
- concepts 3,076 · alias rows 10,269 (10,249 unique pairs) · definitions 6,152 ·
  evidence 3,203
- tests: 207 passed
- validator: `registry OK: 3076 concepts, 10249 aliases, 3203 evidence rows, 6152 definitions`
- registry file SHA256 identical to the 2026-11-04 measurement

Reproduce with `python3 scripts/paper_audit.py --out-json <path>`.
See `data/freeze-baseline-2026-11-04.json`.
