import json
import subprocess
import sys
from pathlib import Path

import pytest

from mke.interfaces.reader import Reader, Request
from tests.source_discovery_support import cli_payloads, native_cli


def test_verified_page_not_same_named_replacement(tmp_path: Path) -> None:
    root = tmp_path / "授权"
    subprocess.run([sys.executable, "-I", "scripts/revisit_example.py", str(root)], check=True)
    db = tmp_path / "test.sqlite"
    one, two = (root / n / "指引.pdf" for n in ("甲", "乙"))
    for doc in (one, two):
        cli_payloads(native_cli(db, "ingest", str(doc), "--json"))
    reader = Reader(db, None, root)
    hits = reader.read(Request(action="literal", query="扫码"))["hits"]
    pages = [reader.read(Request(action="page", reference=h["reference"])) for h in hits]
    assert pages[0]["text"] == pages[1]["text"]
    assert pages[0]["image"] and pages[1]["image"] and pages[0]["image"] != pages[1]["image"]
    assert all(p["verification"] == "verified_pdf" for p in pages)
    assert str(tmp_path) not in json.dumps(pages)
    outside = tmp_path / "外部.pdf"
    one.rename(outside)
    one.symlink_to(outside)
    lost = [reader.read(Request(action="page", reference=h["reference"])) for h in hits]
    assert sum(p["image"] is None for p in lost) == 1
    one.unlink()
    one.write_bytes(two.read_bytes())
    assert lost == [reader.read(Request(action="page", reference=h["reference"])) for h in hits]
    assert all(p["text"] == pages[0]["text"] for p in lost)
    with pytest.raises(ValueError):
        Request.model_validate(
            {"action": "page", "reference": hits[0]["reference"], "path": str(outside)}
        )


def test_browser_can_only_navigate_validated_active_or_exact_old_text(tmp_path: Path) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "rev.sqlite"
    source, _ = publish_pages(db, ("🛠扫码后恢复可租。",))
    reader = Reader(db, (source,), tmp_path)
    hit = reader.read(Request(action="literal", query="扫码"))["hits"][0]
    cite = reader.read(Request(action="cite", reference=hit["reference"], start=1, end=3))
    assert cite["text"] == "扫码"
    publish_pages(db, ("新版恢复可租",), evidence_prefix="new")
    opened = reader.read(Request(action="open", reference=cite["note"]))
    assert opened["original"]["state"] == "historical_only"
    assert opened["original"]["text"] == "扫码" and opened["available"] == 0
    assert (
        reader.read(Request(action="page", reference=cite["reference"]))["state"]
        == "historical_only"
    )
    page_request = Request(action="page", reference=cite["reference"], require_active=True)
    with pytest.raises(ValueError, match="active"):
        reader.read(page_request)


def test_same_asset_republished_keeps_historical_original(tmp_path: Path) -> None:
    from mke.application import KnowledgeEngine

    root = tmp_path / "forms"
    subprocess.run([sys.executable, "-I", "scripts/revisit_example.py", str(root)], check=True)
    db = tmp_path / "same.sqlite"
    path = root / "甲" / "指引.pdf"
    cli_payloads(native_cli(db, "ingest", str(path), "--json"))
    reader = Reader(db, None, root)
    original = reader.read(Request(action="literal", query="扫码"))
    hit = original["hits"][0]
    page_request = Request(action="page", reference=hit["reference"])
    before = reader.read(page_request)
    cli_payloads(native_cli(db, "ingest", str(path), "--json"))
    refreshed = reader.read(Request(action="open", reference=hit["note"]))
    assert refreshed["original"]["state"] == "historical_only"
    assert refreshed["candidates"][0]["evidence"]["publication_revision"] == 2
    assert before["image"] == reader.read(page_request)["image"]
    with pytest.raises(ValueError, match="snapshot"):
        reader.read(Request(action="page", reference=hit["reference"], edition=original["edition"]))
    # A reader must not recover or otherwise modify a live owner's unfinished Run.
    owner = KnowledgeEngine(db)
    try:
        pending = owner.create_run(hit["evidence"]["source_id"])
        assert reader.read(page_request)["image"] == before["image"]
        import sqlite3

        with sqlite3.connect(db) as conn:
            assert (
                conn.execute("SELECT state FROM runs WHERE run_id=?", (pending.run_id,)).fetchone()[
                    0
                ]
                == pending.state.value
            )
    finally:
        owner.close()


def test_copying_a_suggestion_keeps_its_exception_in_context(tmp_path: Path) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "scope.sqlite"
    publish_pages(db, ("扫码可恢复可租。",))
    reader = Reader(db, None, tmp_path)
    note = reader.read(Request(action="literal", query="扫码"))["hits"][0]["note"]
    line = "回场须检测后才恢复可租。"
    publish_pages(db, ("例外。" + line + "另见附表。",), fingerprint="b")
    compared = reader.read(Request(action="open", reference=note))
    suggestion = compared["candidates"][0]
    page = reader.read(Request(action="page", reference=suggestion["reference"]))
    assert page["citation"]["text"] == line
    assert page["citation"]["query"] == "扫码"
    assert suggestion["overlap"] in line


def test_wrapped_negative_can_be_copied_then_reopened_and_reselected(tmp_path: Path) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "reading.sqlite"
    line = "下雨时北入口不\n可刷卡通行。"
    publish_pages(db, ("绿证已核，可刷卡通行。",))
    publish_pages(db, ("值班安排。" + line + "请等候。",), fingerprint="b")
    r = Reader(db, None, tmp_path)
    note = r.read(Request(action="literal", query="绿证"))["hits"][0]["note"]
    candidate = r.read(Request(action="open", reference=note))["candidates"][0]
    page = r.read(Request(action="page", reference=candidate["reference"]))
    c = page["citation"]
    assert c["text"] == line and c["note"].startswith("「" + line + "」")
    assert r.read(Request(action="open", reference=c["note"]))["original"]["text"] == line
    chosen = r.read(Request(action="cite", reference=c["reference"], start=5, end=8))
    assert r.read(Request(action="open", reference=chosen["note"]))["original"]["text"] == "下雨时"


def test_long_match_requires_manual_selection_for_both_routes(tmp_path: Path) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "long.sqlite"
    publish_pages(db, ("绿证已核，可刷卡通行。",))
    line = "下雨时" + "需核对" * 200 + "不可刷卡通行。"
    publish_pages(db, (line,), fingerprint="b")
    r = Reader(db, None, tmp_path)
    note = r.read(Request(action="literal", query="绿证"))["hits"][0]["note"]
    candidate = r.read(Request(action="open", reference=note))["candidates"][0]
    literal = r.read(Request(action="literal", query="下雨时"))["hits"][0]
    for hit in (literal, candidate):
        c = r.read(Request(action="page", reference=hit["reference"]))["citation"]
        assert c["requires_selection"] and not c["note"]
        with pytest.raises(ValueError):
            r.read(Request(action="open", reference=hit["reference"]))
        chosen = r.read(
            Request(action="cite", reference=c["reference"], start=len(line) - 7, end=len(line))
        )
        assert (
            r.read(Request(action="open", reference=chosen["note"]))["original"]["text"]
            == "不可刷卡通行。"
        )


@pytest.mark.parametrize(
    ("selection", "marked"),
    [
        ("可直接入场。", "…「可直接入场。」"),
        ("雨天的南门", "「雨天的南门」…"),
        ("可直接入场", "…「可直接入场」…"),
        ("南门", "…「南门」…"),
    ],
)
def test_legacy_and_manual_fragments_keep_the_exact_range_and_expose_omissions(
    tmp_path: Path, selection: str, marked: str
) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "partial.sqlite"
    line = "雨天的南门不可直接入场。"
    text = "周知。" + line + "请等候。"
    publish_pages(db, (text,))
    r = Reader(db, None, tmp_path)
    hit = r.read(Request(action="literal", query="南门"))["hits"][0]
    start = text.index(selection)
    partial = r.read(
        Request(action="cite", reference=hit["reference"], start=start, end=start + len(selection))
    )
    assert marked in partial["note"] and "节选" in partial["note"]
    assert line not in partial["note"]
    legacy = "「" + selection + "」\n" + partial["note"].split("\n", 1)[1]
    for note in [legacy, partial["reference"], partial["note"]]:
        page = r.read(Request(action="page", reference=note))
        assert page["citation"]["note"] == partial["note"]
        result = r.read(Request(action="open", reference=note))
        assert result["original"]["text"] == selection
        assert result["original"]["start"] == start
        assert result["selection_context"]["text"] == line
        assert result["selection_context"]["omitted_before"] == marked.startswith("…")
        assert result["selection_context"]["omitted_after"] == marked.endswith("…")
        assert result["selection_context"]["clipped"] is False
    with pytest.raises(ValueError):
        r.read(Request(action="open", reference=legacy.replace(selection, "伪造")))


def test_bounded_partial_context_preserves_explicit_selection(tmp_path: Path) -> None:
    from tests.source_discovery_support import publish_pages

    db = tmp_path / "large.sqlite"
    text = "甲" * 1000 + "指定文本" + "乙" * 1000
    publish_pages(db, (text,))
    reader = Reader(db, None, tmp_path)
    preview = reader.read(Request(action="literal", query="指定文本"))["hits"][0]
    chosen = reader.read(
        Request(action="cite", reference=preview["reference"], start=1000, end=1004)
    )
    assert "…「指定文本」…" in chosen["note"]
    result = reader.read(Request(action="open", reference=chosen["note"]))
    context = result["selection_context"]
    assert context["clipped"] and len(context["text"]) <= 704
    assert context["text"] == text[context["start"] : context["end"]]
    assert result["original"]["text"] == "指定文本"
