"""Deterministic terminology lint driven by the fusion-terms registry.

Reads (read-only) ``terms/registry/aliases.tsv``,
``artifacts/terminology_substitutions.tsv`` and an optional profile file under
``terms/profiles/<name>.yaml``, then reports occurrences of deprecated /
forbidden / profile-specific wording in Markdown or plain text.

Design notes
------------
* Deterministic: no network, no randomness, stable ordering (file, line, column).
* Advisory: the caller decides what to do with the findings.
* False-positive guards:
    - inline code spans (``...``) are masked;
    - lines inside fenced code blocks are skipped;
    - file-name tokens (``foo.md``) are masked;
    - ``terms/registry`` GOOD entries (preferred / alias) shield their own
      occurrences, longest first, so ``ITER记账单位`` never fires ``记账``;
    - a bad term that is a substring of a longer GOOD term occurring at the
      same position is not reported;
    - an occurrence inside a curated allow-context phrase
      (``terms/registry/scope_exceptions.tsv``) is exempted;
    - an occurrence glued to an unknown neighbour character (a likely
      compound such as 中性束注入器 or 封闭磁面) is downgraded to
      ``scope_decision="review"`` instead of being reported as an error;
      only a standalone occurrence is ``strict``.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field, replace
from pathlib import Path

DEFAULT_REGISTRY = "terms/registry"
DEFAULT_SUBSTITUTIONS = "artifacts/terminology_substitutions.tsv"
DEFAULT_PROFILES_DIR = "terms/profiles"
DEFAULT_SCOPE_EXCEPTIONS = "scope_exceptions.tsv"

TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".rst"}

# ``foo.md`` / ``bar.tar.gz`` style tokens: masked before matching so that a
# file name never produces a terminology finding.
_FILENAME_TOKEN = re.compile(
    r"[^\s，。；：、（）()「」\"'`]+\."
    r"(?:md|markdown|txt|rst|py|json|ya?ml|toml|csv|tsv|docx?|pptx?|xlsx?|pdf)\b",
    re.IGNORECASE,
)

_INLINE_CODE = re.compile(r"`[^`]*`")
_FENCE = re.compile(r"^\s*(```|~~~)")

# Default severities by entry kind; a profile entry may override per audience.
_DEFAULT_SEVERITY = {
    "forbidden": "error",
    "deprecated": "warning",
}


@dataclass(frozen=True)
class BadTerm:
    term: str
    kind: str
    suggestion: str
    concept_id: str | None = None
    source: str | None = None
    scope: str = "global"
    lang: str = "zh"
    severity_by_audience: dict[str, str] = field(default_factory=dict)

    def severity(self, audience: str) -> str:
        if audience in self.severity_by_audience:
            return self.severity_by_audience[audience]
        # Short CJK words (<= 2 chars) have no context and collide with ordinary
        # prose (扰动 is normal physics wording; only *disruption* is meant).
        # They stay reportable but are downgraded to a warning.
        if self.kind == "forbidden" and _is_short_cjk(self.term):
            return "warning"
        return _DEFAULT_SEVERITY.get(self.kind, "warning")


@dataclass
class Registry:
    bad: list[BadTerm] = field(default_factory=list)
    protected: set[str] = field(default_factory=set)
    scope_exceptions: dict[str, list[str]] = field(default_factory=dict)


def _is_short_cjk(term: str) -> bool:
    """True for terms of <= 2 CJK characters (no ASCII letters/digits)."""
    if not term or len(term) > 2:
        return False
    return all("\u4e00" <= ch <= "\u9fff" for ch in term)


def _iter_tsv(path: Path) -> list[tuple[int, list[str]]]:
    rows: list[tuple[int, list[str]]] = []
    if not path.exists():
        return rows
    for lineno, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        rows.append((lineno, [c.strip() for c in line.split("\t")]))
    return rows


def load_scope_exceptions(
    root: Path,
    registry_dir: str = DEFAULT_REGISTRY,
    filename: str = DEFAULT_SCOPE_EXCEPTIONS,
) -> dict[str, list[str]]:
    """Load curated allow-context phrases keyed by the bad surface form.

    Rows are ``term<TAB>allowed_context<TAB>reason``.  Blank lines and ``#``
    comments are ignored.  A malformed row is ignored here; the registry gate
    validates the file separately.
    """
    out: dict[str, list[str]] = {}
    for _lineno, cols in _iter_tsv(root / registry_dir / filename):
        if len(cols) < 2:
            continue
        term, context = cols[0], cols[1]
        if not term or not context:
            continue
        contexts = out.setdefault(term, [])
        if context not in contexts:
            contexts.append(context)
    return out


def _context_needs_review(ch: str) -> bool:
    """True when a neighbouring character makes the match a likely compound.

    Whitespace, punctuation/symbols and a small set of grammatical particles
    are safe boundaries.  Anything else (CJK content chars, ASCII letters or
    digits) is treated as a compound/unknown context and routed to review.
    """
    if not ch:
        return False
    if ch.isspace():
        return False
    if unicodedata.category(ch)[0] in {"P", "S", "Z"}:
        return False
    if (
        ch
        in "的在为是由将与及或被把对从于以等时中内上下来后前和但若则且并而也还都就才只更最很已会能可要应须需得使让令"
    ):
        return False
    return True


def load_substitutions(root: Path, path: str = DEFAULT_SUBSTITUTIONS) -> list[BadTerm]:
    """Rows of the generated substitution table (``alias preferred status lang note``)."""
    out: list[BadTerm] = []
    p = root / path
    for lineno, f in _iter_tsv(p):
        if len(f) < 3:
            continue
        alias, preferred, status = f[0], f[1], f[2]
        if status not in _DEFAULT_SEVERITY:
            continue
        out.append(
            BadTerm(
                term=alias,
                kind=status,
                suggestion=preferred,
                concept_id=None,
                source=f"{path}:{lineno}",
                scope="global",
                lang=f[3] if len(f) > 3 else "zh",
            )
        )
    return out


def merge_substitutions(
    root: Path,
    bad: list[BadTerm],
    path: str = DEFAULT_SUBSTITUTIONS,
) -> list[BadTerm]:
    """Fill missing suggestions from the generated substitution table.

    ``aliases.tsv`` is the source of truth for which terms are bad.  The
    generated TSV can lag behind a registry edit, so a row whose term is no
    longer a current bad term is ignored rather than resurrected.
    """
    suggestions: dict[str, str] = {}
    for entry in load_substitutions(root, path):
        if entry.term and entry.suggestion:
            suggestions.setdefault(entry.term, entry.suggestion)
    out: list[BadTerm] = []
    for entry in bad:
        if not entry.suggestion and entry.term in suggestions:
            entry = replace(entry, suggestion=suggestions[entry.term])
        out.append(entry)
    return out


def load_registry(root: Path, registry_dir: str = DEFAULT_REGISTRY) -> Registry:
    """Build the bad-term index and the protected (good-term) set."""
    reg = Registry()
    aliases_path = root / registry_dir / "aliases.tsv"
    concepts_path = root / registry_dir / "concepts.tsv"

    concepts: dict[str, tuple[str, str]] = {}
    for _lineno, f in _iter_tsv(concepts_path):
        if len(f) < 4:
            continue
        concepts[f[0]] = (f[2], f[3])

    bad: list[BadTerm] = []
    protected: set[str] = set()

    for _lineno, f in _iter_tsv(aliases_path):
        if len(f) < 4:
            continue
        alias, concept_id, lang, kind = f[0], f[1], f[2], f[3]
        comment = f[4] if len(f) > 4 else ""
        if kind in _DEFAULT_SEVERITY:
            pref_zh, pref_en = concepts.get(concept_id, ("", ""))
            suggestion = _suggestion_from_comment(comment, pref_zh, pref_en)
            bad.append(
                BadTerm(
                    term=alias,
                    kind=kind,
                    suggestion=suggestion,
                    concept_id=concept_id,
                    source=f"{registry_dir}/aliases.tsv:{_lineno}",
                    scope="global",
                    lang=lang,
                )
            )
        elif kind in ("preferred", "alias"):
            protected.add(alias)

    for pref_zh, pref_en in concepts.values():
        for token in (pref_zh, pref_en):
            if token:
                protected.add(token)

    # Protected strings that are themselves bad terms would cancel each other;
    # drop them so a bad term always stays reportable.
    bad_terms = {b.term for b in bad}
    protected -= bad_terms

    reg.bad = bad
    reg.protected = protected
    reg.scope_exceptions = load_scope_exceptions(root, registry_dir)
    return reg


def _suggestion_from_comment(comment: str, pref_zh: str, pref_en: str) -> str:
    """Prefer the explicit ``正确为 X`` / ``应为 X`` hint, else the concept name."""
    for marker in ("正确为", "应为"):
        idx = comment.find(marker)
        if idx >= 0:
            tail = comment[idx + len(marker) :].strip()
            # ``正确为 清理`` / ``正确为「清理」`` -> first whitespace-delimited chunk
            tail = tail.split("(")[0].split("（")[0].strip()
            tail = tail.strip("「」\"'。.;；")
            if tail:
                return tail.split("，")[0].split(",")[0].strip()
    return pref_zh or pref_en or ""


def load_profile(
    root: Path, name: str, profiles_dir: str = DEFAULT_PROFILES_DIR
) -> list[BadTerm]:
    """Load ``terms/profiles/<name>.yaml``. Missing file -> empty list."""
    p = root / profiles_dir / f"{name}.yaml"
    if not p.exists():
        return []
    import yaml  # local import: only needed when a profile is requested

    data = yaml.safe_load(p.read_text("utf-8")) or {}
    out: list[BadTerm] = []
    for entry in data.get("terms") or []:
        term = (entry.get("term") or "").strip()
        if not term:
            continue
        severity = entry.get("severity") or {}
        if not isinstance(severity, dict):
            severity = {}
        out.append(
            BadTerm(
                term=term,
                kind=str(entry.get("kind") or "forbidden"),
                suggestion=str(entry.get("suggestion") or ""),
                concept_id=None,
                source=f"profile:{name}",
                scope=f"profile:{name}",
                severity_by_audience={str(k): str(v) for k, v in severity.items()},
            )
        )
    return out


def mask_line(line: str) -> str:
    """Replace spans that must not be matched with spaces (keeps columns)."""
    masked = _INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line)
    masked = _FILENAME_TOKEN.sub(lambda m: " " * len(m.group(0)), masked)
    return masked


def _protected_spans(masked: str, protected: set[str]) -> list[tuple[int, int]]:
    """Spans of known-good terms, in *original* line coordinates.

    Matching happens on a whitespace-stripped compact string so that
    ``ITER 记账单位`` (space inserted by CJK/Latin typography) still shields
    the ``记账`` inside it; the span is then mapped back to the original
    column offsets.
    """
    keep = [i for i, ch in enumerate(masked) if not ch.isspace()]
    compact = "".join(masked[i] for i in keep)
    spans: list[tuple[int, int]] = []
    compact_lower = compact.lower()
    for good in protected:
        needle = good.replace(" ", "")
        if len(needle) < 2:
            continue
        if _ascii_only(needle):
            hay, ndl = compact_lower, needle.lower()
        else:
            hay, ndl = compact, needle
        start = 0
        while True:
            idx = hay.find(ndl, start)
            if idx < 0:
                break
            spans.append((keep[idx], keep[idx + len(ndl) - 1] + 1))
            start = idx + 1
    return spans


def _iter_text_files(targets: list[Path]) -> list[Path]:
    files: list[Path] = []
    for t in targets:
        if t.is_file():
            files.append(t)
        elif t.is_dir():
            for p in sorted(t.rglob("*")):
                if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
                    if any(part.startswith(".") for part in p.parts):
                        continue
                    files.append(p)
    return sorted(dict.fromkeys(files))


def lint_text(
    text: str,
    *,
    bad: list[BadTerm],
    protected: set[str],
    file: str,
    audience: str,
    profile: str | None,
    scope_exceptions: dict[str, list[str]] | None = None,
    context_scope: bool = True,
) -> list[dict]:
    """Lint text; ``context_scope`` separates strict hits from review cases.

    A bad term is exempted when it sits inside a curated allow-context phrase.
    Otherwise, when ``context_scope`` is true and the match is glued to a
    neighbouring content character (a likely compound whose sense cannot be
    decided mechanically), it is reported with ``scope_decision="review"``
    and warning severity.  A standalone occurrence stays ``strict`` and keeps
    the entry's normal severity.
    """
    exceptions = scope_exceptions or {}
    findings: list[dict] = []
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        masked = mask_line(line)
        spans = _protected_spans(masked, protected)
        for entry in bad:
            term = entry.term
            if not term:
                continue
            haystack = masked.lower() if _ascii_only(term) else masked
            needle = term.lower() if _ascii_only(term) else term
            start = 0
            while True:
                idx = haystack.find(needle, start)
                if idx < 0:
                    break
                end = idx + len(term)
                if _covered(idx, end, spans):
                    start = idx + 1
                    continue
                if _in_allowed_context(masked, idx, end, exceptions.get(term, ())):
                    start = end
                    continue
                prev_ch = masked[idx - 1] if idx > 0 else ""
                next_ch = masked[end] if end < len(masked) else ""
                ambiguous = context_scope and (
                    _context_needs_review(prev_ch) or _context_needs_review(next_ch)
                )
                decision = "review" if ambiguous else "strict"
                severity = "warning" if ambiguous else entry.severity(audience)
                findings.append(
                    {
                        "term": term,
                        "rule": f"{entry.kind}",
                        "suggestion": entry.suggestion,
                        "concept_id": entry.concept_id,
                        "source": entry.source,
                        "scope": entry.scope,
                        "scope_decision": decision,
                        "profile": profile,
                        "audience": audience,
                        "file": file,
                        "line": lineno,
                        "column": idx + 1,
                        "snippet": line.strip()[:200],
                        "severity": severity,
                    }
                )
                start = end
    # One finding per (term, position): a global registry entry wins over the
    # same term contributed by a profile (keep the more precise provenance).
    dedup: dict[tuple, dict] = {}
    for f in findings:
        key = (f["file"], f["line"], f["column"], f["term"])
        prev = dedup.get(key)
        if prev is None or (prev["concept_id"] is None and f["concept_id"] is not None):
            dedup[key] = f
    out = list(dedup.values())
    out.sort(key=lambda f: (f["file"], f["line"], f["column"], f["term"]))
    return out


def _ascii_only(term: str) -> bool:
    return all(ord(ch) < 128 for ch in term)


def _covered(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(s <= start and end <= e and (e - s) > (end - start) for s, e in spans)


_NEGATION_CHARS = set("不非未无没")


def _in_allowed_context(
    line: str, start: int, end: int, contexts: list[str] | tuple[str, ...]
) -> bool:
    for context in contexts:
        if not context:
            continue
        if _ascii_only(context):
            haystack = line.lower()
            needle = context.lower()
        else:
            haystack = line
            needle = context
        pos = haystack.find(needle)
        while pos >= 0:
            if pos <= start and end <= pos + len(context):
                # "不封闭磁面" must not be swallowed by the 封闭磁面 exemption.
                prefix = line[max(0, pos - 2) : pos]
                if not any(ch in _NEGATION_CHARS for ch in prefix):
                    return True
            pos = haystack.find(needle, pos + 1)
    return False


def lint_paths(
    root: Path,
    paths: list[Path],
    *,
    profile: str | None = None,
    audience: str = "internal",
    registry_dir: str = DEFAULT_REGISTRY,
    substitutions: str = DEFAULT_SUBSTITUTIONS,
    profiles_dir: str = DEFAULT_PROFILES_DIR,
    include_substitutions: bool = True,
) -> list[dict]:
    reg = load_registry(root, registry_dir)
    bad = list(reg.bad)
    if include_substitutions:
        bad = merge_substitutions(root, bad, substitutions)
    protected = set(reg.protected)

    if profile:
        prof_bad = load_profile(root, profile, profiles_dir)
        bad.extend(prof_bad)
        protected |= {p.suggestion for p in prof_bad if p.suggestion}
        protected |= {b.suggestion for b in prof_bad if b.suggestion}

    findings: list[dict] = []
    for p in _iter_text_files(paths):
        rel = _display_path(root, p)
        findings.extend(
            lint_text(
                p.read_text("utf-8", errors="replace"),
                bad=bad,
                protected=protected,
                file=rel,
                audience=audience,
                profile=profile,
                scope_exceptions=reg.scope_exceptions,
            )
        )
    return findings


def _display_path(root: Path, p: Path) -> str:
    try:
        return str(p.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(p)


def to_json(findings: list[dict], *, meta: dict | None = None) -> str:
    payload = {
        "contract": "fusion-term-lint/v1",
        "meta": meta or {},
        "count": len(findings),
        "findings": findings,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1)
