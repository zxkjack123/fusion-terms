import json
import zipfile
from pathlib import Path
import importlib.util

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location(
    "collector", ROOT / "scripts/collect_terminology_signals.py"
)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


def test_extract_patterns_independent_fixture():
    text = "“壁调理”应改为“壁处理”。中文（neutron）术语不该用。"
    rows = collector.extract_signals(text, "s1:7", "ws")
    pairs = {(r["wrong"], r["right"]) for r in rows if r["pattern"] == "correction"}
    assert ("壁调理", "壁处理") in pairs
    assert any(r["term_context"] for r in rows)
    assert any(
        r["pattern"] == "parenthetical" and r["right"] == "neutron" for r in rows
    )


def test_keyword_not_candidate():
    assert collector.extract_signals("术语译名", "s:1") == []


def test_left_length_limit():
    assert (
        collector.extract_signals("甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳改成新词", "s:1")
        == []
    )


def test_left_no_punctuation():
    assert collector.extract_signals("旧：词改成新词", "s:1") == []


def test_human_filter_and_depth(tmp_path):
    evs = [
        {
            "type": "user/message",
            "data": {"source": {"kind": "user"}, "content": "A改为B"},
            "seq": 1,
        },
        {
            "type": "user/message",
            "data": {"source": {"kind": "agent-inbox"}, "content": "C改为D"},
            "seq": 2,
        },
    ]
    p = tmp_path / "session.v4.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in evs))
    assert collector.parse_json_lines(p.read_text()) == evs
    records = collector.human_records(evs, "ws", "sid")
    assert [r["text"] for r in records] == ["A改为B"]


def test_docx_revision_fixture(tmp_path):
    p = tmp_path / "x.docx"
    xml = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:ins><w:r><w:t>壁调理改为壁处理</w:t></w:r></w:ins></w:document>'
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", xml)
    texts = collector.extract_office_texts(p)
    assert texts == ["壁调理改为壁处理"]


def test_registry_status_readonly(tmp_path):
    reg = tmp_path / "terms" / "registry"
    reg.mkdir(parents=True)
    (reg / "aliases.tsv").write_text(
        "alias\tconcept_id\tkind\nwall\tc1\tforbidden\naccepted\tc2\talias\nobsolete\tc2\tdeprecated\n",
        encoding="utf8",
    )
    (reg / "concepts.tsv").write_text(
        "concept_id\tpreferred_zh\tpreferred_en\nc1\t壁\twall\nc2\t旧词\told\n",
        encoding="utf8",
    )
    assert collector.registry_status("wall", "x", tmp_path) == "已为 preferred"
    # right 侧已有 preferred 覆盖时，也应视为已入库
    assert collector.registry_status("未收录旧写法", "壁", tmp_path) == "已为 preferred"
    # 首尾空白不影响精确查询
    assert (
        collector.registry_status("未收录旧写法", " 壁 ", tmp_path) == "已为 preferred"
    )
    # 可接受 alias 不能被误标成 deprecated/forbidden
    assert (
        collector.registry_status("未收录旧写法", "accepted", tmp_path) == "已为 alias"
    )
    assert (
        collector.registry_status("obsolete", "", tmp_path)
        == "已为 alias(deprecated/forbidden)"
    )
    # 空 right 不应参与查询，避免把空值误判为命中
    assert collector.registry_status("未收录旧写法", "", tmp_path) == "未收录"
    assert not (reg / "aliases.tsv").read_text().endswith("壁处理")


def test_domain_filter_positive_and_negative_anchors():
    positive = collector.extract_signals("托卡马克偏滤器的旧称应改为偏滤器", "s:1")
    negative = collector.extract_signals("回父级的旧模式应改为协调者", "s:2")
    generic = collector.extract_signals("旧名字改成新名字", "s:3")
    kept, stats = collector.filter_domain_rows(positive + negative + generic)
    assert any(r["right"] == "偏滤器" for r in kept)
    assert not any(r["wrong"] == "回父级" for r in kept)
    assert not any(r["wrong"] == "旧名字" for r in kept)
    assert stats["domain_filtered_rows"] == 2


def test_depth_limit(tmp_path):
    from collections import Counter

    (tmp_path / "deep" / "deeper").mkdir(parents=True)
    (tmp_path / "root.docx").touch()
    (tmp_path / "deep" / "yes.docx").touch()
    (tmp_path / "deep" / "deeper" / "no.docx").touch()
    assert sorted(
        p.name for p in collector.bounded_files(tmp_path, 1, 100, Counter())
    ) == ["root.docx", "yes.docx"]


def test_file_limit(tmp_path):
    from collections import Counter

    for name in ["a.txt", "b.docx", "c.docx"]:
        (tmp_path / name).touch()
    stats = Counter()
    assert [p.name for p in collector.bounded_files(tmp_path, 4, 1, stats)] == ["a.txt"]
    assert stats["file_limit_reached"] == 1


def test_office_comments_and_body_exclusion(tmp_path):
    for ext, part, xml in [
        (
            "docx",
            "word/comments.xml",
            '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:comment w:id="7"><w:p><w:r><w:t>错译甲</w:t></w:r></w:p></w:comment></w:comments>',
        ),
        (
            "pptx",
            "ppt/comments/comment1.xml",
            '<p:cmLst xmlns:p="urn:p"><p:cm idx="3"><p:text>错译甲</p:text></p:cm></p:cmLst>',
        ),
        (
            "xlsx",
            "xl/comments1.xml",
            '<comments><commentList><comment ref="A1"><text><t>错译甲</t></text></comment></commentList></comments>',
        ),
        (
            "xlsx",
            "xl/threadedComments/threadedComment1.xml",
            '<ThreadedComments><threadedComment ref="A1"><text>错译甲</text></threadedComment></ThreadedComments>',
        ),
    ]:
        p = tmp_path / ("fixture." + ext)
        with zipfile.ZipFile(p, "w") as z:
            z.writestr(part, xml)
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>正文不该用</w:t></w:r></w:p></w:document>',
            )
        assert collector.extract_office_texts(p) == ["错译甲"]


def test_verbatim_and_blank_review():
    text = "旧词改成新词\n术语原文保留\t空格  。"
    rows = collector.aggregate(collector.extract_signals(text, "sid:42", "ws"), {})
    assert json.loads(rows[0]["逐字原文"]) == ["旧词改成新词"]
    assert all(r["审核结论"] == "" for r in rows)
    assert json.loads(rows[0]["来源定位"]) == [{"证据": "sid:42", "工作区": "ws"}]


def test_real_session_anchor():
    # 原始事件: --home-gw--/480e33e7-2918-4aed-8b1a-5fccc5af4110:18
    event = {
        "type": "user/message",
        "seq": 18,
        "time": 1795559174279,
        "data": {
            "content": [
                {
                    "type": "text",
                    "text": "只回一行「1124 OK」，不要调用工具、不要检索。",
                }
            ],
            "source": {
                "kind": "user",
                "rpcId": "cdbeb2ac-487e-4ab4-8e8d-a94edb71f1e0",
                "clientTimeZone": "Asia/Shanghai",
            },
            "role": "user",
            "id": "b87c2a8c-633a-4f45-990b-84bddbbb422e",
        },
        "surfaceOp": "append",
    }
    records = collector.human_records(
        [event], "--home-gw--", "480e33e7-2918-4aed-8b1a-5fccc5af4110"
    )
    assert len(records) == 1
    assert records[0]["text"] == "只回一行「1124 OK」，不要调用工具、不要检索。"
    assert records[0]["location"] == "480e33e7:18"
    assert collector.extract_signals(records[0]["text"], records[0]["location"]) == []


def test_cli_window_and_no_approval(tmp_path):
    import subprocess
    import sys
    import os

    sessions = tmp_path / "sessions"
    (sessions / "ws" / "sid").mkdir(parents=True)
    payload = json.dumps(
        {
            "type": "user/message",
            "seq": 7,
            "data": {"source": {"kind": "user"}, "content": "分流器改成偏滤器"},
        }
    ).encode()
    zipped = subprocess.run(
        ["zstd", "-q", "-c"], input=payload, capture_output=True, check=True
    ).stdout
    (sessions / "ws" / "sid" / "session.v4.jsonl.zstd").write_bytes(zipped)
    office = tmp_path / "office"
    office.mkdir()
    old = office / "old.docx"
    old.write_bytes(b"invalid old file must not be opened")
    os.utime(old, (0, 0))
    out = tmp_path / "out"
    command = [
        sys.executable,
        str(ROOT / "scripts/collect_terminology_signals.py"),
        "--session-root",
        str(sessions),
        "--office-root",
        str(office),
        "--out",
        str(out),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    stats = json.loads((out / "采集统计.json").read_text())
    assert (
        stats["session_files"],
        stats["human_messages"],
        stats["office_documents"],
        stats["candidate_count"],
    ) == (1, 1, 0, 1)
    import csv

    with (out / "术语候选待审.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert rows[0]["审核结论"] == "" and rows[0]["原写法"] == "分流器"
    assert stats["domain_filter_enabled"] is True
    assert stats["domain_filtered_rows"] == 0
    assert stats["domain_kept_rows"] == 1
    # 消息截断为警告，仍写出可用部分结果。
    (sessions / "ws" / "sid" / "session.v4.jsonl.zstd").write_bytes(
        subprocess.run(
            ["zstd", "-q", "-c"],
            input=payload + b"\n" + payload,
            capture_output=True,
            check=True,
        ).stdout
    )
    limited = subprocess.run(
        command + ["--max-messages", "1"], capture_output=True, text=True
    )
    assert limited.returncode == 0
    assert json.loads((out / "采集统计.json").read_text())["truncated"] is True
    assert json.loads((out / "采集统计.json").read_text())["truncated_reason"] == [
        "max_messages"
    ]


def test_cli_domain_filter_can_be_disabled_and_preserves_raw_detail(tmp_path):
    import csv
    import subprocess
    import sys

    sessions = tmp_path / "sessions"
    (sessions / "ws" / "sid").mkdir(parents=True)
    payload = json.dumps(
        {
            "type": "user/message",
            "seq": 7,
            "data": {"source": {"kind": "user"}, "content": "回父级改成协调者"},
        }
    ).encode()
    zipped = subprocess.run(
        ["zstd", "-q", "-c"], input=payload, capture_output=True, check=True
    ).stdout
    (sessions / "ws" / "sid" / "session.v4.jsonl.zstd").write_bytes(zipped)
    office = tmp_path / "office"
    office.mkdir()
    out = tmp_path / "out"
    command = [
        sys.executable,
        str(ROOT / "scripts/collect_terminology_signals.py"),
        "--session-root",
        str(sessions),
        "--office-root",
        str(office),
        "--out",
        str(out),
    ]

    filtered = subprocess.run(command, capture_output=True, text=True)
    assert filtered.returncode == 0, filtered.stderr
    stats = json.loads((out / "采集统计.json").read_text())
    assert stats["candidate_count"] == 0
    assert stats["raw_hits"] == 1
    assert stats["domain_filtered_rows"] == 1 and stats["domain_kept_rows"] == 0
    with (out / "候选明细全量.tsv").open() as f:
        detail = list(csv.DictReader(f, delimiter="\t"))
    assert len(detail) == 1 and detail[0]["原写法"] == "回父级"

    unfiltered = subprocess.run(
        command + ["--no-domain-filter"], capture_output=True, text=True
    )
    assert unfiltered.returncode == 0, unfiltered.stderr
    stats = json.loads((out / "采集统计.json").read_text())
    assert stats["candidate_count"] == 1
    assert stats["domain_filter_enabled"] is False
    assert stats["domain_filtered_rows"] == 0 and stats["domain_kept_rows"] == 1


def test_degraded_and_all_unreadable(tmp_path):
    import subprocess
    import sys

    sessions = tmp_path / "sessions"
    sessions.mkdir()
    office = tmp_path / "office"
    office.mkdir()
    (office / "bad.docx").write_bytes(b"not zip")
    good = office / "good.docx"
    with zipfile.ZipFile(good, "w") as z:
        z.writestr("word/document.xml", "<document/>")
    out = tmp_path / "out"
    command = [
        sys.executable,
        str(ROOT / "scripts/collect_terminology_signals.py"),
        "--session-root",
        str(sessions),
        "--office-root",
        str(office),
        "--out",
        str(out),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    stats = json.loads((out / "采集统计.json").read_text())
    assert result.returncode == 0
    assert stats["degraded"] is True
    assert stats["degraded_count"] == 1 and stats["office_documents_read"] == 1
    good.write_bytes(b"now also broken")
    failed = subprocess.run(command, capture_output=True, text=True)
    assert failed.returncode == 1
    assert json.loads((out / "采集统计.json").read_text())["office_documents_read"] == 0


def test_minimum_term_length():
    assert not any(
        r["pattern"] == "correction"
        for r in collector.extract_signals("甲应改为新词", "s:1")
    )


def test_backtick_rejected():
    assert collector.extract_signals("旧`词改成新词", "s:1") == []


def test_bare_arrow_rejected():
    assert collector.extract_signals("旧词→新词", "s:1") == []


def test_quote_is_sentence():
    rows = collector.extract_signals("前面无关。旧词改成新词。后面无关", "s:1")
    assert rows[0]["text"] == "旧词改成新词。"
    assert not collector.valid_term("不要")
    assert not collector.valid_term("aa=bb")
    assert not collector.valid_term("1234")


def test_pair_aggregation():
    rows = collector.extract_signals(
        "旧词改成新词", "s:1", "ws"
    ) + collector.extract_signals("旧词宜作新词", "s:2", "ws")
    result = collector.aggregate(rows, {})
    assert len(result) == 1
    assert result[0]["出现次数"] == 2
    assert json.loads(result[0]["逐字原文"]) == ["旧词改成新词"]
    assert result[0]["审核结论"] == ""


def test_missing_registry_fails(tmp_path):
    import pytest

    with pytest.raises(FileNotFoundError):
        collector.load_registry(tmp_path)
