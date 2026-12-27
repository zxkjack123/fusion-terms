#!/usr/bin/env python3
"""Audit registry definitions with the context-scoped terminology scanner.

Reads ``terms/registry/definitions.tsv`` and reports bad surface forms in two
classes: ``strict`` (standalone occurrence, normal severity) and ``review``
(glued to an unknown neighbour character, likely a compound; needs a human).
Occurrences inside a curated phrase in ``terms/registry/scope_exceptions.tsv``
are exempted and not reported.

Exit code 0 means the audit ran; ``--fail-on-strict`` returns 1 when strict
findings exist.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.term_lint import DEFAULT_REGISTRY, lint_text, load_registry  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default=str(REPO_ROOT))
    p.add_argument("--registry-dir", default=DEFAULT_REGISTRY)
    p.add_argument("--definitions", default="terms/registry/definitions.tsv")
    p.add_argument("--format", choices=("json", "text"), default="json")
    p.add_argument("--decision", choices=("all", "strict", "review"), default="all")
    p.add_argument("--fail-on-strict", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve()
    reg = load_registry(root, args.registry_dir)
    path = root / args.definitions
    findings: list[dict] = []
    all_hits: list[dict] = []
    rows_with_findings: set[int] = set()
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        print(
            f"audit_definition_terms: empty definitions file: {path}", file=sys.stderr
        )
        return 2
    for lineno, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) != 4:
            print(
                f"audit_definition_terms: {path}:{lineno}: expected 4 tab-separated "
                f"columns, got {len(cols)}",
                file=sys.stderr,
            )
            return 2
        concept_id, lang, text, source = cols[0], cols[1], cols[2], cols[3]
        if not concept_id or not lang or not text or not source:
            print(
                f"audit_definition_terms: {path}:{lineno}: empty required field",
                file=sys.stderr,
            )
            return 2
        got = lint_text(
            text,
            bad=reg.bad,
            protected=reg.protected,
            file=str(path.relative_to(root)),
            audience="internal",
            profile=None,
            scope_exceptions=reg.scope_exceptions,
        )
        hits = []
        for f in got:
            if not f.get("scope_decision"):
                f["scope_decision"] = "strict"
            # Same-language check only: a Chinese bad term must not be matched
            # against an English definition and vice versa.
            entry_lang = _entry_lang(reg.bad, f["term"], f["source"])
            if entry_lang and lang and entry_lang != lang:
                continue
            f["matched_concept_id"] = f.get("concept_id")
            f["concept_id"] = concept_id
            f["lang"] = lang
            f["definition_line"] = lineno
            f["line"] = lineno
            all_hits.append(f)
            if args.decision == "all" or f["scope_decision"] == args.decision:
                hits.append(f)
        if hits:
            rows_with_findings.add(lineno)
            findings.extend(hits)

    by_decision = Counter(f["scope_decision"] for f in all_hits)
    summary = {
        "rows": len(lines),
        "rows_with_findings": len(rows_with_findings),
        "findings": len(findings),
        "strict": by_decision.get("strict", 0),
        "review": by_decision.get("review", 0),
        "strict_total": by_decision.get("strict", 0),
        "review_total": by_decision.get("review", 0),
    }
    if args.format == "json":
        print(
            json.dumps(
                {
                    "contract": "fusion-definition-term-audit/v1",
                    "meta": {
                        "definitions": args.definitions,
                        "registry_dir": args.registry_dir,
                        "decision": args.decision,
                    },
                    "summary": summary,
                    "findings": findings,
                },
                ensure_ascii=False,
                indent=1,
            )
        )
    else:
        for f in findings:
            print(
                f"{f['file']}:{f['line']} [{f['scope_decision']}/{f['rule']}] "
                f"{f['term']} -> {f['suggestion']} ({f['concept_id']})"
            )
        print(json.dumps(summary, ensure_ascii=False))
    if args.fail_on_strict and summary["strict_total"]:
        return 1
    return 0


def _entry_lang(bad, term: str, source: str) -> str | None:
    for b in bad:
        if b.term == term and b.source == source:
            return b.lang
    return None


if __name__ == "__main__":
    sys.exit(main())
