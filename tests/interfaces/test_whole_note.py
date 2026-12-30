"""A note may contain claims, damaged copies and valid references in any order."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from mke.interfaces.reader import Reader, Request
from tests.source_discovery_support import CLI, native_cli, publish_pages


def batch(db: Path, text: str, *scope: str, code: int = 0) -> dict[str, Any]:
    proc = subprocess.run(
        [CLI, "--db", db, "revisit", *scope, "--note", "-", "--json"],
        text=True,
        input=text,
        capture_output=True,
        timeout=30,
    )
    assert proc.returncode == code, proc.stderr
    assert "私人批注" not in proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def setup_note(db: Path) -> list[dict[str, Any]]:
    publish_pages(db, ("蓝色画册按号登记。", "桌签须在入口领取。", "借阅证核对后转交装帧室。"))
    reader = Reader(db, None, db.parent)
    return [
        reader.read(Request(action="literal", query=word))["hits"][0]
        for word in ("画册", "桌签", "借阅证")
    ]


def test_partial_note_keeps_last_item_its_second_candidate_and_continuation(tmp_path: Path):
    db = tmp_path / "notes.sqlite"
    a, b, c = setup_note(db)
    publish_pages(
        db,
        ("借阅证核对后转交记录归档。", "今天转交装帧室的改送二楼。", "转交装帧处。"),
        fingerprint="b",
    )
    text = "\r\n\r\n".join(("私人批注", a["note"], b["note"][:-13], c["note"], a["reference"]))
    result = batch(db, text, "--all-active", code=3)
    assert result["schema_version"] == "mke.note.v1"
    assert result["total"] == 4 and result["resolved"] == 3
    assert result["scope"]["scanned"] == 6
    one, bad, last, duplicate = result["items"]
    assert [x["position"] for x in result["items"]] == [1, 2, 3, 4]
    assert [x["line"] for x in result["items"]] == [5, 9, 13, 15]
    assert one["presentation"] == last["presentation"] == "exact"
    assert bad["status"] == "unavailable" and "桌签" not in str(bad)
    assert duplicate["duplicate_of"] == 1 and duplicate["presentation"] == "unverified"
    assert last["citation"] == c
    assert last["next_offset"] == 2 and last["available"] == 3
    notice = last["candidates"][1]
    assert "二楼" in notice["quotation"]["text"] and not notice["query_hit"]
    assert (
        batch(db, notice["note"], "--all-active")["items"][0]["citation"]["text"]
        == notice["quotation"]["text"]
    )
    tail = native_cli(
        db,
        "revisit",
        "--all-active",
        "--reference",
        c["reference"],
        "--offset",
        "2",
        "--snapshot",
        last["snapshot"],
        "--json",
    )
    assert json.loads(tail.stdout)["returned"] == 1
    publish_pages(db, ("别的通知。",), fingerprint="c")
    with pytest.raises(ValueError):
        Reader(db, None, tmp_path).read(
            Request(action="open", reference=c["reference"], snapshot=last["snapshot"])
        )


def test_changed_words_are_separate_from_resolved_evidence_and_single_remains_strict(
    tmp_path: Path,
):
    db = tmp_path / "notes.sqlite"
    a, b, c = setup_note(db)
    altered = b["note"].replace("须在", "私人批注无需在")
    proc = native_cli(db, "revisit", "--all-active", "--reference", altered, "--json")
    assert proc.returncode == 1 and "私人批注" not in proc.stdout + proc.stderr
    text = "\n".join((a["note"], altered, c["note"], "私人批注"))
    result = batch(db, text, "--all-active", code=3)
    item = result["items"][1]
    assert item["presentation"] == "mismatch" and item["citation"] == b
    assert not result["single"] and result["needs_attention"] == 1
    reader = Reader(db, None, tmp_path)
    assert reader.read(Request(action="note", note=text))["items"] == result["items"]
    assert reader.read(Request(action="note", note=b["note"]))["single"]
    assert not reader.read(Request(action="note", note=altered))["single"]


def test_restriction_history_and_unavailable_items_do_not_leak(tmp_path: Path):
    db = tmp_path / "notes.sqlite"
    a, _, c = setup_note(db)
    publish_pages(db, ("保密内容。",), "hidden.pdf", "b")
    r = Reader(db, None, tmp_path)
    private = r.read(Request(action="literal", query="保密"))["hits"][0]
    publish_pages(db, ("新版内容。",), evidence_prefix="new")
    text = "\n".join((a["note"], private["note"], c["note"]))
    scope = ("--source-id", a["evidence"]["source_id"])
    result = batch(db, text, *scope, code=3)
    assert result["items"][2]["state"] == "historical_only"
    assert result["scope"]["scanned"] == 1
    assert "hidden.pdf" not in str(result) and "保密" not in str(result)
    assert private["reference"] not in str(result)
    for replacement in (private["reference"][:-1], "mke1.", "mke2.x", "mke1.A"):
        assert result == Reader(db, (scope[1],), tmp_path).read(
            Request(action="note", note=text.replace(private["reference"], replacement))
        )
    publish_pages(db, ("借阅证核对后转交装帧室。",), fingerprint="c")
    assert result == batch(db, text, *scope, code=3)


def test_note_limits_are_visible_and_do_not_return_prefix(tmp_path: Path):
    db = tmp_path / "notes.sqlite"
    a, _, _ = setup_note(db)
    for text in ("私人批注" * 6000, ("私人批注 " + a["reference"] + "\n") * 17):
        assert batch(db, text, "--all-active", code=1)["problem"] == "note_too_large"
    result = batch(db, "私人批注", "--all-active", code=3)
    assert result["total"] == 0 and result["items"] == []


def test_unknown_and_missing_codes_leave_visible_gaps(tmp_path: Path):
    db = tmp_path / "notes.sqlite"
    a, b, c = setup_note(db)
    missing = b["note"].rsplit("\n", 1)[0]
    summary = batch(db, "\n\n".join((a["note"], missing, c["note"])), "--all-active", code=3)
    assert [r["status"] for r in summary["items"]] == ["resolved", "unavailable", "resolved"]
    assert summary["items"][2]["citation"] == c
    raw = "私人批注 " + a["reference"] + "，mke1." + c["reference"]
    second = batch(db, raw, "--all-active", code=3)
    assert [r["status"] for r in second["items"]] == ["resolved", "unavailable", "resolved"]
    assert second["items"][2]["citation"] == c


def test_note_response_contract_and_exact_limits(tmp_path: Path):
    from mke.interfaces.revisit_schemas import NoteResult

    fixture = Path("tests/fixtures/revisit-v1/note-response-schema.json")
    assert NoteResult.model_json_schema() == json.loads(fixture.read_text())
    db = tmp_path / "notes.sqlite"
    a, _, _ = setup_note(db)
    text = "\n".join([a["reference"]] * 16)
    result = batch(db, text.ljust(65536), "--all-active")
    assert result["total"] == result["resolved"] == 16
    assert result["items"][-1]["duplicate_of"] == 1
    with pytest.raises(ValueError):
        NoteResult.model_validate({**result, "resolved": 15})
