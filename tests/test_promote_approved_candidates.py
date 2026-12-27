"""审批安全边界的独立字面预言。"""

import importlib.util
import os
from pathlib import Path
import csv
import subprocess
import sys
import tempfile

import pytest


SCRIPT = Path(
    os.environ.get(
        "PROMOTE_SCRIPT",
        Path(__file__).resolve().parents[1] / "scripts/promote_approved_candidates.py",
    )
)


@pytest.fixture
def bridge():
    assert SCRIPT.exists(), "审批转换功能尚未实现"
    spec = importlib.util.spec_from_file_location("bridge", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row(decision="", mode="parenthetical", registry="未收录"):
    return {
        "序号": "1",
        "原写法": "测试译名",
        "建议写法": "test term",
        "处置建议": "人工核对；禁止自动入库；模式=" + mode,
        "审核结论": decision,
        "registry 现状": registry,
        "逐字原文": "测试译名（test term）",
        "来源定位": "session:1",
    }


@pytest.mark.parametrize("decision", ["", " ", "maybe", "true", "待审核"])
def test_unreviewed_never_imported(bridge, decision):
    rows, stats, issues = bridge.convert([row(decision)], "src", "url")
    assert rows == []
    assert stats["未审核"] == 1


@pytest.mark.parametrize("decision", ["reject", "拒绝", "否", "n", "no", " REJECT "])
def test_rejection_never_imported(bridge, decision):
    rows, stats, issues = bridge.convert([row(decision)], "src", "url")
    assert rows == []
    assert stats["否决"] == 1


@pytest.mark.parametrize(
    "decision", ["approve", "approved", "批准", "是", "y", "yes", " APPROVED "]
)
def test_approval_pair(bridge, decision):
    rows, stats, issues = bridge.convert([row(decision)], "src", "url")
    assert len(rows) == 1
    assert (rows[0]["term"], rows[0]["status"], rows[0]["zh"]) == (
        "test term",
        "approved",
        "测试译名",
    )
    assert rows[0]["evidence_quote"] == "测试译名（test term）"
    assert stats["批准"] == 1


def test_unknown_mapping_is_visible_conflict(bridge):
    rows, stats, issues = bridge.convert([row("approve", "mystery")], "src", "url")
    assert len(rows) == 1
    assert rows[0]["status"] == "conflict"
    assert stats["映射失败"] == 1
    assert issues and "mystery" in issues[0]


@pytest.mark.parametrize(
    "mode,action",
    [
        ("correction", "deprecated"),
        ("error_expression", "forbidden"),
        ("correction,parenthetical", "unknown"),
    ],
)
def test_unsupported_disposition_not_importable(bridge, mode, action):
    rows, stats, issues = bridge.convert([row("approve", mode)], "src", "url")
    assert rows[0]["status"] == "conflict"
    assert rows[0]["term"] == "测试译名"
    assert rows[0]["action"] == action
    assert issues


def test_recurrence_and_preferred(bridge):
    rows, stats, issues = bridge.convert(
        [
            row("approve", "correction", "已为 alias(deprecated/forbidden)"),
            row("approve", registry="已为 preferred"),
        ],
        "src",
        "url",
    )
    assert len(rows) == 1
    assert rows[0]["action"] == "recurrence_evidence"
    assert rows[0]["status"] == "conflict"
    assert stats["已在库跳过"] == 1


def test_accepted_alias_is_already_covered(bridge):
    rows, stats, issues = bridge.convert(
        [row("approve", registry="已为 alias")], "src", "url"
    )
    assert rows == []
    assert stats["已在库跳过"] == 1


def test_stable_and_separate_counts(bridge):
    data = [row("approve"), row("reject"), row(""), row("approve", "mystery")]
    a = bridge.convert(data, "src", "url")
    b = bridge.convert(data, "src", "url")
    assert bridge.render(a[0]) == bridge.render(b[0])
    assert a[1] == {"批准": 2, "否决": 1, "未审核": 1, "映射失败": 1, "已在库跳过": 0}


def test_tsv_safe_for_line_based_importer(bridge):
    data = row("approve")
    data["逐字原文"] = "第一行\t引文\n第二行"
    output = bridge.render(bridge.convert([data], "src", "url")[0])
    assert len(output.splitlines()) == 2
    assert len(output.splitlines()[0].split("\t")) == len(
        output.splitlines()[1].split("\t")
    )


def test_cli_default_dry_run_and_path_guard(bridge):
    with tempfile.TemporaryDirectory(prefix="cli-check-") as directory:
        review, out = Path(directory) / "review.tsv", Path(directory) / "diff.tsv"
        data = [row("approve"), row("reject"), row(), row("approve", "mystery")]
        with review.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), delimiter="\t")
            writer.writeheader()
            writer.writerows(data)
        command = [
            sys.executable,
            str(SCRIPT),
            "--review",
            str(review),
            "--out",
            str(out),
            "--source",
            "src",
            "--evidence-url",
            "url",
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == 0
        assert not out.exists()
        assert "批准 2 条" in result.stderr and "否决 1 条" in result.stderr
        assert "未审核 1 条" in result.stderr and "映射失败 1 条" in result.stderr
        assert "mystery" in result.stderr and "conflict" in result.stdout
        result = subprocess.run(
            command + ["--write"], capture_output=True, text=True, timeout=30
        )
        assert result.returncode != 0
        assert not out.exists()
        result = subprocess.run(
            command + ["--write", "--dry-run"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0 and "approved" in result.stdout
        assert not out.exists()


def test_real_importer_dry_run(bridge):
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="import-check-") as directory:
        diff = Path(directory) / "diff.tsv"
        data = row("approve")
        data["建议写法"] = "approval bridge synthetic acceptance anchor"
        diff.write_text(
            bridge.render(
                bridge.convert(
                    [data, row("approve", "correction")], "test", "test:review"
                )[0]
            )
        )
        registry = {
            path: path.read_bytes() for path in (repo / "terms/registry").glob("*.tsv")
        }
        result = subprocess.run(
            [
                sys.executable,
                str(repo / "scripts/import_approved_terms.py"),
                "--diff",
                str(diff),
                "--source",
                "test",
                "--evidence-url",
                "test:review",
                "--dry-run",
            ],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "Processing 1 entries" in result.stdout
        assert "New concepts:    1" in result.stdout
        assert "New aliases:     2" in result.stdout
        assert "New evidence:    1" in result.stdout
        assert "[DRY RUN] No files modified." in result.stdout
        assert all(path.read_bytes() == content for path, content in registry.items())
