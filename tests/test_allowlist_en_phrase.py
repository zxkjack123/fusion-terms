from __future__ import annotations

from pathlib import Path

from scripts.registry_batch_verify import Corpus, check_allowlist


def _write_allowlist_fixture(root: Path, *, allowlist_en: str) -> Corpus:
    terms = root / "terms"
    registry = terms / "registry"
    registry.mkdir(parents=True)
    (registry / "concepts.tsv").write_text(
        "# concept_id\tcategory\tpreferred_zh\tpreferred_en\tpreferred_abbr\tstatus\tnotes\tsource\n"
        "neutral-beam-injection\theating\t中性束注入\tneutral beam injection\tNBI\tactive\t\tcorpus\n",
        encoding="utf-8",
    )
    (terms / "allowlist_zh.txt").write_text("中性束注入\n", encoding="utf-8")
    (terms / "allowlist_en.txt").write_text(allowlist_en, encoding="utf-8")
    return Corpus(root)


def test_allowlist_phrase_requires_hyphenated_concept_id(tmp_path: Path) -> None:
    corpus = _write_allowlist_fixture(tmp_path, allowlist_en="ITER\n")

    violations = check_allowlist(corpus, ["neutral-beam-injection"])

    assert {violation.rule for violation in violations} == {"allow_en_not_listed"}


def test_allowlist_phrase_passes_when_hyphenated_concept_id_is_listed(
    tmp_path: Path,
) -> None:
    corpus = _write_allowlist_fixture(
        tmp_path, allowlist_en="ITER\nneutral-beam-injection\n"
    )

    violations = check_allowlist(corpus, ["neutral-beam-injection"])

    assert violations == []


def test_allowlist_en_rejects_whitespace_line(tmp_path: Path) -> None:
    corpus = _write_allowlist_fixture(
        tmp_path, allowlist_en="neutral beam injection\nneutral-beam-injection\n"
    )

    violations = check_allowlist(corpus, ["neutral-beam-injection"])

    assert {violation.rule for violation in violations} == {"allowlist_en_whitespace"}


def test_allowlist_en_rejects_blank_line(tmp_path: Path) -> None:
    corpus = _write_allowlist_fixture(
        tmp_path, allowlist_en="ITER\n\nneutral-beam-injection\n"
    )

    violations = check_allowlist(corpus, ["neutral-beam-injection"])

    assert {violation.rule for violation in violations} == {"allowlist_en_whitespace"}


def test_blank_preferred_zh_is_not_required_in_allowlist(tmp_path: Path) -> None:
    corpus = _write_allowlist_fixture(tmp_path, allowlist_en="neutral-beam-injection\n")
    concepts = corpus.concepts_path
    concepts.write_text(
        "# concept_id\tcategory\tpreferred_zh\tpreferred_en\tpreferred_abbr\tstatus\tnotes\tsource\n"
        "neutral-beam-injection\theating\t\tneutral beam injection\tNBI\tactive\t\tcorpus\n",
        encoding="utf-8",
    )
    (tmp_path / "terms" / "allowlist_zh.txt").write_text("", encoding="utf-8")

    fresh = Corpus(tmp_path)
    violations = check_allowlist(fresh, ["neutral-beam-injection"])

    assert violations == []


def test_repository_allowlist_covers_all_multiword_preferred_en() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    corpus = Corpus(repo_root)
    phrase_ids = [
        cid
        for cid, (_, fields) in corpus.concepts().items()
        if len(fields) > 3 and " " in fields[3]
    ]

    violations = check_allowlist(corpus, phrase_ids)
    en_violations = [
        violation
        for violation in violations
        if violation.rule in {"allow_en_not_listed", "allowlist_en_whitespace"}
    ]

    assert en_violations == []
