#!/usr/bin/env python3
"""fusion-term-lint — deterministic terminology check for fusion prose.

Examples
--------
    python3 scripts/fusion_term_lint.py --profile pB-Fuel-Cycle \
        --audience external --format json tests/fixtures/term_lint/

    cat draft.md | python3 scripts/fusion_term_lint.py --format text

Exit codes: 0 = no findings, 1 = findings present, 2 = usage / IO error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.term_lint import (  # noqa: E402
    DEFAULT_PROFILES_DIR,
    DEFAULT_REGISTRY,
    DEFAULT_SUBSTITUTIONS,
    lint_paths,
    to_json,
)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fusion-term-lint",
        description="Deterministic terminology lint driven by the fusion-terms registry.",
    )
    p.add_argument("paths", nargs="*", help="files or directories (default: stdin)")
    p.add_argument("--profile", default=None, help="profile name under terms/profiles/")
    p.add_argument(
        "--audience",
        choices=("internal", "external"),
        default="internal",
        help="who reads the text; profile entries may map severities per audience",
    )
    p.add_argument("--format", choices=("json", "text"), default="json")
    p.add_argument("--root", default=str(REPO_ROOT), help="repository root (default: repo)")
    p.add_argument("--registry-dir", default=DEFAULT_REGISTRY)
    p.add_argument("--substitutions", default=DEFAULT_SUBSTITUTIONS)
    p.add_argument("--profiles-dir", default=DEFAULT_PROFILES_DIR)
    p.add_argument(
        "--no-substitutions",
        action="store_true",
        help="ignore artifacts/terminology_substitutions.tsv (registry only)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve()
    paths = [Path(x) for x in args.paths]

    meta = {
        "profile": args.profile,
        "audience": args.audience,
        "registry_dir": args.registry_dir,
        "substitutions": None if args.no_substitutions else args.substitutions,
    }

    if not paths:
        if sys.stdin.isatty():
            print("fusion-term-lint: no input (give a path or pipe text)", file=sys.stderr)
            return 2
        text = sys.stdin.read()
        from pipeline.term_lint import (  # local import
            lint_text,
            load_registry,
            load_substitutions,
        )

        reg = load_registry(root, args.registry_dir)
        bad = list(reg.bad)
        seen = {b.term for b in bad}
        if not args.no_substitutions:
            for b in load_substitutions(root, args.substitutions):
                if b.term not in seen:
                    bad.append(b)
                    seen.add(b.term)
        protected = set(reg.protected)
        if args.profile:
            from pipeline.term_lint import load_profile

            prof = load_profile(root, args.profile, args.profiles_dir)
            bad.extend(prof)
            protected |= {b.suggestion for b in prof if b.suggestion}
        findings = lint_text(
            text,
            bad=bad,
            protected=protected,
            file="<stdin>",
            audience=args.audience,
            profile=args.profile,
            scope_exceptions=reg.scope_exceptions,
        )
    else:
        missing = [str(p) for p in paths if not p.exists()]
        if missing:
            print(f"fusion-term-lint: no such path: {', '.join(missing)}", file=sys.stderr)
            return 2
        findings = lint_paths(
            root,
            paths,
            profile=args.profile,
            audience=args.audience,
            registry_dir=args.registry_dir,
            substitutions=args.substitutions,
            profiles_dir=args.profiles_dir,
            include_substitutions=not args.no_substitutions,
        )

    if args.format == "json":
        print(to_json(findings, meta=meta))
    else:
        for f in findings:
            print(
                f"{f['file']}:{f['line']}:{f['column']} "
                f"{f['severity']} [{f['rule']}] {f['term']} -> {f['suggestion']} "
                f"({f['source']})"
            )
        print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
