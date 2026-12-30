"""Use only the consumer import and the native Evidence descriptor shape."""

import json
from hashlib import sha256
from typing import Any

import pytest

from mke.revisit import compare


def row(key: str, text: str) -> dict[str, Any]:
    return {
        "text": text,
        "evidence": {
            "evidence_id": "ev_" + key,
            "source_id": "src_" + key,
            "content_fingerprint": "sha256:" + sha256(key.encode()).hexdigest(),
            "publication_id": "pub_" + key,
            "publication_revision": 1,
            "run_id": "run_" + key,
            "locator": {"kind": "page", "start": 1, "end": 1},
            "original_utf8_bytes": len(text.encode()),
            "evidence_text_sha256": "sha256:" + sha256(text.encode()).hexdigest(),
        },
    }


LINE = "灯架、灯具入库扫码后，可自动恢复可租状态。"
OLD = row("a", "🪄" + LINE)
LATE = row("b", "南仓户外回场灯具须经检测台确认后才恢复可租。灯架和室内灯具照旧。")


def check(active: list[dict[str, Any]], **kw: Any) -> dict[str, Any]:
    return compare(original=OLD, active=active, query="扫码", start=1, end=1 + len(LINE), **kw)


def test_diversity_scope_and_continuation() -> None:
    rows = [OLD, LATE, row("c", "食堂扫码"), row("d", LINE), row("e", LINE + "页脚")]
    result = check(rows, limit=2)
    assert result == check(rows[::-1], limit=2)
    assert result["original"]["text"] == LINE
    assert result["original"]["state"] == "active"
    assert result["scope"]["scanned"] == 5
    assert result["available"] == 4
    assert result["next_offset"] == 2
    assert result["candidates"][1]["overlap"] == "恢复可租"
    assert result["candidates"][1]["evidence"] == LATE["evidence"]
    assert not result["candidates"][1]["query_hit"]
    tail = check(rows, offset=2, snapshot=result["scope"]["snapshot"])
    assert tail["next_offset"] is None
    assert any(c["overlap"] == "扫码" for c in tail["candidates"])
    assert "南仓" not in json.dumps(check([OLD]), ensure_ascii=False)
    with pytest.raises(ValueError):
        check(rows[:-1], offset=2, snapshot=result["scope"]["snapshot"])
    with pytest.raises(ValueError):
        check(rows, offset=2)


def test_no_text_assurance_or_implicit_scope() -> None:
    result = check([row("x", "露天设备先验再出借")])
    assert result["available"] == 0 and result["limitations"]
    assert result["original"]["state"] == "historical_only"
    assert check([])["scope"]["scanned"] == 0
    with pytest.raises(ValueError):
        check([{**LATE, "text": "changed"}])
    with pytest.raises(ValueError):
        check([OLD, OLD])
    with pytest.raises(ValueError):
        check([], limit=True)


def test_overlap_ignores_padding_and_diversifies_punctuation() -> None:
    original = row("form", "A–B–C    自动恢复可租。")
    rows = [row("one", "A–B–C"), row("two", "自动恢复可租"), row("three", "自动恢复可租。")]
    result = compare(
        original=original, active=rows, query="分组", start=0, end=len(original["text"])
    )
    assert result["available"] == 3
    assert result["candidates"][1]["overlap"] == "A–B–C"


def test_mixed_timestamp_and_many_distinct_pages() -> None:
    rows = [row(str(i), "灯具入库扫码后" + str(i)) for i in range(15)]
    voice = row("voice", "回场后恢复可租")
    voice["evidence"]["locator"] = {"kind": "timestamp_ms", "start": 950, "end": 2070}
    rows += [voice, LATE]
    first = check(rows, limit=2)
    assert first["available"] == 17
    assert first["candidates"][1]["overlap"] == "恢复可租"
    all_hits = first["candidates"].copy()
    while first["next_offset"] is not None:
        first = check(rows, offset=first["next_offset"], snapshot=first["scope"]["snapshot"])
        all_hits.extend(first["candidates"])
    assert len({c["evidence"]["evidence_id"] for c in all_hits}) == len(all_hits) == 17
    assert voice["evidence"] in [c["evidence"] for c in all_hits]


@pytest.mark.parametrize(
    "exception",
    [
        "雨天的南门不可直接入场。",
        "雨天的南门不\n可直接入场。",
        "雨天的南门\n不可直接入场。",
        "雨天的南门不可直接入场！”",
    ],
)
def test_matching_words_are_not_a_quote(exception: str) -> None:
    guide = "绿牌已验，可直接入场。"
    original = row("guide", guide)
    candidate = row("notice", "门禁说明。" + exception + "请等候。")
    result = compare(original=original, active=[candidate], query="绿牌已", start=0, end=len(guide))
    hit = result["candidates"][0]
    assert hit["overlap"].startswith("可直接入场")
    quote = hit["quotation"]
    assert quote == {"text": exception, "start": 5, "end": 5 + len(exception)}
    assert candidate["text"][quote["start"] : quote["end"]] == exception
    assert hit["start"] > quote["start"]


def test_never_offer_an_automatic_quote_from_clipped_context() -> None:
    target = "仅当" + "特定条件" * 140 + "都满足时，禁止自动恢复可租。"
    result = check([row("long", target)])
    assert result["candidates"][0]["quotation"] is None
    assert "恢复可租" in result["candidates"][0]["excerpt"]
