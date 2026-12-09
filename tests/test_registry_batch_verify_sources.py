"""Anchor tests for the T-6194 widening of ``definitions`` source provenance.

Before T-6194 the ``definitions`` mode accepted only the bare ``corpus`` bucket
plus the three external standards, so every definition written from the
Fitzpatrick tearing-mode book (``FITZPATRICK-tearing-book``) and every
``corpus:<slug>`` row was reported ``def_source_unknown`` even though the
``concepts`` source column accepts both.  These tests pin the widened rule from
both sides, so a future narrowing cannot pass silently.
"""

from __future__ import annotations

import pytest

from scripts.registry_batch_verify import (
    CORPUS_SLUG_RE,
    DEF_SOURCE_FORBIDDEN,
    DEF_SOURCE_PREFIXES,
    DEF_SOURCE_WHITELIST,
    _definition_source_violations,
)

LOC = "terms/registry/definitions.tsv:1"


@pytest.mark.parametrize(
    "source",
    [
        "corpus",
        "corpus:callaghan2025-ch1-zh-sec08",
        "corpus:fitzpatrick-tearing-book",
        "FITZPATRICK-tearing-book",
        "GB/T-4960.9",
        "ITER-glossary",
        "IAEA-safety-glossary",
        "translated:IAEA-safety-glossary",
        "https://example.org/def",
    ],
)
def test_accepted_sources_produce_no_violation(source: str) -> None:
    assert _definition_source_violations("demo", source, LOC) == []


@pytest.mark.parametrize(
    "source",
    [
        "internal:dict-improvements",  # bare internal: is rejected, unlike internal:TODO
        "corpus:",
        "corpus: leading-space",
        "corpusx:slug",
        "FITZPATRICK",
        "fitzpatrick-tearing-book",  # lowercase does not match the series prefix
        "",
    ],
)
def test_rejected_sources_still_bite(source: str) -> None:
    violations = _definition_source_violations("demo", source, LOC)
    assert [v.rule for v in violations] == ["def_source_unknown"]


def test_forbidden_source_uses_its_own_rule() -> None:
    violations = _definition_source_violations("demo", DEF_SOURCE_FORBIDDEN, LOC)
    assert [v.rule for v in violations] == ["def_source_forbidden"]


def test_widening_is_deliberately_narrow() -> None:
    assert DEF_SOURCE_PREFIXES == ("FITZPATRICK-",)
    assert "corpus" in DEF_SOURCE_WHITELIST
    assert CORPUS_SLUG_RE.match("corpus:x-y.z_1") is not None


def test_message_advertises_the_new_forms() -> None:
    message = _definition_source_violations("demo", "internal:x", LOC)[0].detail
    assert "corpus:<slug>" in message
    assert "FITZPATRICK-<…>" in message


def test_real_registry_rows_from_the_book_are_accepted_on_the_real_corpus() -> None:
    """Anchor on the actual corpus: every FITZPATRICK row in definitions.tsv passes."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    definitions = root / "terms" / "registry" / "definitions.tsv"
    seen = 0
    for line in definitions.read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) < 4 or not fields[3].startswith("FITZPATRICK-"):
            continue
        seen += 1
        assert _definition_source_violations(fields[0], fields[3], LOC) == [], line
    assert seen >= 40, f"expected the book's definition rows to exist, saw {seen}"
