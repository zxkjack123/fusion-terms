# Licence Matrix and Redistribution Policy

**Status: NOTHING IN THIS MATRIX HAS BEEN LEGALLY VERIFIED.**
Every row below is `UNVERIFIED`. This file records the *default policy* until a human
does the rights check. It is not legal advice and does not assert that any use is lawful.

Owner decision (2026-11-04): when third-party redistribution cannot be confirmed,
publish **terms + source pointer + SHA256 only**, and withhold verbatim definitions.

## 1. Code

| Asset | Current licence | Status |
|---|---|---|
| Repository code (`pipeline/`, `scripts/`, `tests/`) | MIT (`LICENSE`) | Clear |

## 2. Data by source class

| Source class | Rows affected | Rights status | Default export policy | Blocking question |
|---|---:|---|---|---|
| `IAEA-safety-glossary` | 787 concepts / 858 defs / 782 evidence | UNVERIFIED | pointer_only for definitions; terms + pointer + hash publishable | Does IAEA permit reuse of glossary text in derived datasets? |
| `GB/T-4960.9` | 340 concepts / 617 defs / 372 evidence | UNVERIFIED | pointer_only | Standard text is normally restricted; confirm whether term lists may be republished |
| `ITER-glossary` | 77 concepts / 144 defs / 78 evidence | UNVERIFIED | pointer_only | Site terms of use for glossary reuse |
| `translated:IAEA-safety-glossary` | 705 defs | UNVERIFIED (derivative) | pointer_only | Translation is a derivative work; rights follow the original |
| `translated:ITER-glossary` | 42 defs | UNVERIFIED (derivative) | pointer_only | Same |
| `corpus` | 1,872 concepts / 1,329 defs | UNVERIFIED (unknown corpus) | review_required | What corpus, what licence, are definitions extractive? |
| `internal:dict-improvements` | 2,411 defs | UNVERIFIED (opaque) | review_required | Derived from which dictionary? Author-written or paraphrased? |
| URL-keyed (Oxford, ITER pages) | 46 defs | UNVERIFIED (likely restricted) | pointer_only | Oxford Learner's Dictionaries text is certainly not redistributable |
| `internal:*` (evidence only) | 1,665 evidence rows | Internal record | publishable as provenance label | Confirm these labels are meaningful to an external reader |

## 3. Tiered release model

```
Tier 0  code                                   MIT
Tier 1  project-originated structured fields   CC BY 4.0   (concept_id, category,
       (rights pending confirmation)           preferred_zh/en, alias strings, kind,
                                               lang, relations)
Tier 2  project-originated definitions         CC BY 4.0   ONLY where the author can
       (rights pending confirmation)           assert original authorship
Tier 3  third-party definitions                NOT PUBLISHED — pointer + SHA256 only
Tier 4  source pointer table                   CC BY 4.0   (source id, URL, access date,
                                               hash, row range)
```

Consequence for the manuscript: the released dataset may contain 3,076 concepts and
10,249 alias pairs, but **not** the full 6,152 definitions. Reviewers must be told this
explicitly, and the data descriptor must explain how a user obtains Tier 3 content
from the original sources.

## 4. What must happen before submission

1. Human rights check per row of §2, recorded with date and reviewer.
2. Add a machine-readable `redistributable` column derived from the decision, not from
   guesswork.
3. Add `NOTICE` / `DATA-LICENSE` files splitting Tier 0 / 1 / 2 / 4.
4. Verify that the paper's supplementary package contains **zero** Tier 3 text.
5. If a source cannot be cleared, decide between: (a) pointer-only, (b) remove those
   rows from the public release, (c) remove from the paper's quantitative claims.

## 5. Reviewer-facing statement (draft, not yet usable)

> The public release contains project-originated structured terminology records and
> source pointers. Verbatim definitions from third-party glossaries and standards are
> not redistributed; each such record carries a resolvable source reference and content
> hash so that licensed users can retrieve the original text.

This statement may only be used after §4 items 1–4 are done.
