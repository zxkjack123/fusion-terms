# `evaluation/` — Gold Sets, Baselines, Results

This directory holds **measurement artefacts only**. No synthetic or placeholder data.

| Path | Contents |
|---|---|
| `gold/protocol.md` | link to `docs/publication/protocols/gold-set-protocol.md` |
| `gold/pilot/` | 40-item pilot: items, 3 annotation sheets, adjudication |
| `gold/v1/` | main set (400 items) |
| `baselines/` | one runnable script per baseline (B0–B4) |
| `results/` | raw predictions + derived metric tables |

## Rules

1. `items.tsv` is generated from a frozen snapshot; never hand-edited.
2. Every results table must be regenerable by `run_all.sh` from `git checkout <freeze-tag>`.
3. An annotation file is immutable once committed; corrections go in `adjudication.tsv`.
4. AI-produced labels are stored under `results/ai_*`, never under `gold/`.
5. Empty directories here mean "not started", not "zero errors".
