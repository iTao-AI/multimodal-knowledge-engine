import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.source_discovery_support import cli_payloads, native_cli, publish_pages


def call(db: Path, *args: str) -> dict[str, Any]:
    return cli_payloads(native_cli(db, "revisit", "--json", *args))[0]


def test_real_reopen_with_late_source_and_restricted_scope(tmp_path: Path) -> None:
    root = tmp_path / "forms"
    subprocess.run([sys.executable, "-I", "scripts/revisit_example.py", str(root)], check=True)
    db = tmp_path / "demo.sqlite"
    path = root / "甲" / "指引.pdf"
    cli_payloads(native_cli(db, "ingest", str(path), "--json"))
    normal = native_cli(db, "search", "扫码")
    assert not normal.stdout and "revisit" in normal.stderr
    hits = call(db, "--all-active", "--literal", "扫码")
    hit = hits["hits"][0]
    assert hit["text"] == "灯架、灯具入库扫码后，可自动恢复可租状态。"
    assert str(tmp_path) not in str(hits)
    assert hit["reference"] in hit["note"]
    scope = ("--source-id", hit["evidence"]["source_id"])
    reopen = ("--reference", hit["reference"])
    before = call(db, *scope, *reopen)
    assert before["available"] == 0
    for pdf in (root / "乙" / "指引.pdf", root / "补充.pdf", root / "餐厅.pdf"):
        cli_payloads(native_cli(db, "ingest", str(pdf), "--json"))
    assert before == call(db, *scope, *reopen)
    after = call(db, "--all-active", "--reference", hit["note"])
    assert after["available"] == 3
    assert after["original"]["evidence"] == hit["evidence"]
    assert after["candidates"][1]["overlap"] == "恢复可租"
    assert (
        after["candidates"][0]["evidence"]["content_fingerprint"]
        != hit["evidence"]["content_fingerprint"]
    )
    assert not after["candidates"][1]["query_hit"]
    copied = tmp_path / "copy.sqlite"
    shutil.copyfile(db, copied)
    for target, flags in [
        (copied, ("--all-active", *reopen)),
        (db, ("--source-id", after["candidates"][0]["evidence"]["source_id"], *reopen)),
        (db, ("--all-active", "--reference", hit["note"].replace("扫码", "复核"))),
        (db, ("--all-active", "--reference", hit["reference"] + "0")),
        (db, reopen),
    ]:
        result = native_cli(target, "revisit", "--json", *flags)
        assert (
            result.returncode != 0
            and "灯架" not in result.stdout
            and str(tmp_path) not in result.stdout
        )
    with sqlite3.connect(db) as c:
        c.execute(
            "UPDATE evidence SET text='替换' WHERE evidence_id=?", (hit["evidence"]["evidence_id"],)
        )
    assert native_cli(db, "revisit", "--all-active", *reopen, "--json").returncode != 0


def test_published_history_and_filtered_authority(tmp_path: Path) -> None:
    db = tmp_path / "history.sqlite"
    source, _ = publish_pages(db, ("扫码后，恢复可租。",))
    hit = call(db, "--all-active", "--literal", "扫码")["hits"][0]
    publish_pages(db, ("新规恢复可租",), evidence_prefix="new")
    scope = ("--source-id", source, "--reference", hit["reference"])
    after = call(db, *scope)
    assert after["original"]["state"] == "historical_only"
    assert after["candidates"][0]["evidence"]["publication_revision"] == 2
    assert call(db, "--all-active", "--literal", "扫码")["available"] == 0
    denied, _ = publish_pages(db, ("restricted",), fingerprint="b")
    with sqlite3.connect(db) as c:
        c.execute("UPDATE sources SET active_revision=99 WHERE source_id=?", (denied,))
    assert call(db, *scope) == after
    assert native_cli(db, "revisit", "--all-active", "--literal", "新规", "--json").returncode == 1


@pytest.mark.parametrize("size", [262145, 300000])
def test_over_budget_is_not_a_clean_miss(tmp_path: Path, size: int) -> None:
    db = tmp_path / "large.sqlite"
    publish_pages(db, ("a" * size,))
    result = native_cli(db, "revisit", "--all-active", "--literal", "xx", "--json")
    assert result.returncode == 1 and json.loads(result.stdout)["problem"] == "scope_too_large"


def test_json_contract_and_cli_continuation(tmp_path: Path) -> None:
    from mke.interfaces.revisit_schemas import RevisitResponse

    fixture = Path("tests/fixtures/revisit-v1/cli-response-schema.json")
    assert RevisitResponse.model_json_schema() == json.loads(fixture.read_text())
    db = tmp_path / "pages.sqlite"
    publish_pages(db, tuple(f"行 {i} 扫码。" for i in range(9)))
    args = ("--all-active", "--literal", "扫码")
    first = call(db, *args)
    assert first["next_offset"] == 6
    assert RevisitResponse.model_validate(first)
    tail = call(db, *args, "--offset", "6", "--snapshot", first["scope"]["snapshot"])
    assert tail["next_offset"] is None and tail["returned"] == 3
    assert tail["hits"][2]["evidence"]["locator"]["start"] == 9
    with pytest.raises(ValueError):
        RevisitResponse.model_validate({**first, "returned": 0})
    publish_pages(db, ("irrelevant",), fingerprint="b")
    stale = native_cli(
        db, "revisit", *args, "--offset", "6", "--snapshot", first["scope"]["snapshot"], "--json"
    )
    assert stale.returncode == 1
    assert RevisitResponse.model_validate_json(stale.stdout)


def test_real_pdf_cli_separates_shared_words_from_citable_text(tmp_path: Path) -> None:
    root = tmp_path / "gate"
    subprocess.run([sys.executable, "-I", "scripts/revisit_example.py", str(root)], check=True)
    db = tmp_path / "gate.sqlite"
    cli_payloads(native_cli(db, "ingest", str(root / "通行.pdf"), "--json"))
    hit = call(db, "--all-active", "--literal", "绿牌已")["hits"][0]
    assert hit["text"] == "绿牌已验，可直接入场。"
    cli_payloads(native_cli(db, "ingest", str(root / "南门.pdf"), "--json"))
    item = call(db, "--all-active", "--reference", hit["note"])["candidates"][0]
    assert item["overlap"] == "可直接入场。"
    quote = item["quotation"]
    assert quote["text"] == "雨天的南门不可直接入场。"
    assert quote["start"] < item["start"] < quote["end"]


def test_partial_context_does_not_change_the_original_quote_or_ranked_input(tmp_path: Path) -> None:
    from mke.interfaces.reader import Reader, Request

    db = tmp_path / "clip.sqlite"
    publish_pages(db, ("南门不可通行。",))
    hit = call(db, "--all-active", "--literal", "南门")["hits"][0]
    note = Reader(db, None, tmp_path).read(
        Request(action="cite", reference=hit["reference"], start=3, end=7)
    )
    reopened = call(db, "--all-active", "--reference", note["note"])
    assert reopened["original"]["text"] == "可通行。"
    context = reopened["selection_context"]
    assert context["text"] == "南门不可通行。"
    assert context["omitted_before"] and not context["omitted_after"]
    assert "南门不" not in note["note"]
