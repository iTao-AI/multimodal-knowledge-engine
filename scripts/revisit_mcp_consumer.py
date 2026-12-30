#!/usr/bin/env python3
"""Revisit a quotation using synthetic PDFs, native stdio MCP and the public import.

Run with python -I, an absolute --mke-bin supporting revisit, and a fresh absolute
--work-dir. Only the synthetic owner can discover all Sources. Restricted reads
receive explicit grants. Each comparison must agree with the separate CLI reader.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
from collections.abc import AsyncIterator
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal, NoReturn

import pymupdf
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

type Row = dict[str, Any]
QUERY = "扫码"
LINE = "灯架、灯具入库扫码后，可自动恢复可租状态。"
# Put the sentence beyond the 2,048-byte browse preview.
PREFIX = "库房清单按区域分类，器材编号与存放位置分别登记，交接时核对数量。\n" * 23
GUIDE = ("旧单可自动归档。", PREFIX + "入库要求。" + LINE + "请保留单据。")
CAFE = ("餐厅扫码点餐。",)
NOTICE = ("南仓户外回场灯具须经检测台确认后才恢复可租。灯架和室内灯具照旧。",)


class Failure(RuntimeError):
    """Only constant, public error codes may reach the receipt."""


def require(condition: bool, code: str) -> None:
    if not condition:
        raise Failure(code)


def cli(command: Path, db: Path, *args: str, note: str | None = None) -> Row:
    result = subprocess.run(
        [command, "--db", db, *args, "--json"],
        input=note,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=30,
        check=False,
        cwd=db.parent,
        env=local_env(db),
    )
    require(result.returncode == 0, "cli_failed")
    try:
        raw = json.loads(result.stdout)
    except ValueError:
        raise Failure("invalid_cli_receipt") from None
    require(isinstance(raw, dict), "invalid_cli_receipt")
    return raw


def ingest(command: Path, db: Path, name: str, pages: tuple[str, ...]) -> str:
    path = db.parent / name
    pdf: Any = pymupdf.open()
    with pdf as document:
        for text in pages:
            document.new_page().insert_text((36, 64), text, fontname="china-s", fontsize=11)
        document.save(path)
    payload = cli(command, db, "ingest", str(path))
    require(
        payload.get("ok") is True
        and payload.get("run_state") == "published"
        and type(payload.get("evidence_count")) is int
        and payload.get("evidence_count") == len(pages)
        and isinstance(payload.get("run_id"), str)
        and bool(payload["run_id"]),
        "invalid_ingest_receipt",
    )
    return payload["run_id"]


def select(rows: list[Row]) -> tuple[Row, int, int]:
    hits = [row for row in rows if QUERY in row["text"]]
    # The reader picks the warehouse sentence among literal hits, without a known ID.
    hits = [row for row in hits if "入库" in row["text"]]
    require(len(hits) == 1, "literal_hit_missing_or_ambiguous")
    original = hits[0]
    text = original["text"]
    pos = text.index(QUERY)
    start = text.rfind("。", 0, pos) + 1
    end = text.index("。", pos) + 1
    require(text[start:end] == LINE and start > 0 and end < len(text), "wrong_selection")
    return original, start, end


def local_env(db: Path) -> dict[str, str]:
    return {"HOME": str(db.parent), "PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1"}


LINEAGE = ("source_id", "publication_id", "publication_revision", "run_id", "content_fingerprint")


class Reader:
    """Bind every catalog page, browse page and exact read to one active set."""

    def __init__(self, session: ClientSession) -> None:
        self.session = session
        self.snapshot: Row | None = None

    async def call(self, tool: str, request: Row) -> Row:
        result = await self.session.call_tool(tool, {"request": request})
        value = result.structuredContent
        if result.isError or value is None or value.get("ok") is not True:
            raise Failure("native_tool_failed")
        require(
            len(result.content) == 1
            and result.content[0].type == "text"
            and json.loads(result.content[0].text) == value,
            "structured_text_mismatch",
        )
        authority = value["authority_snapshot"]
        require(bool(authority["active_set_fingerprint"]), "authority_missing")
        if self.snapshot is None:
            self.snapshot = authority
        require(self.snapshot == authority, "authority_changed")
        return value

    async def pages(self, tool: str, request: Row) -> AsyncIterator[Row]:
        request = {**request, "page_size": 1}
        seen: set[str] = set()
        for _ in range(10):
            page = await self.call(tool, request)
            yield page
            selection = page["selection"]
            require(selection["returned"] == 1, "unexpected_page_size")
            if selection["status"] == "complete":
                return
            cursor = selection["next_cursor"]
            require(
                selection["status"] == "more_available" and cursor and cursor not in seen,
                "invalid_continuation",
            )
            seen.add(cursor)
            request = {"cursor": cursor}
        raise Failure("too_many_pages")

    async def read(self, descriptor: Row) -> Row:
        request = {"evidence_id": descriptor["evidence_id"], "max_bytes": 257}
        data = bytearray()
        for _ in range(32):
            chunk = await self.call("read_evidence_v1", request)
            require(chunk["evidence"] == descriptor, "citation_mismatch")
            content = chunk["content"]
            part = content["text"].encode()
            require(
                content["offset_bytes"] == len(data)
                and 0 < len(part) == content["returned_utf8_bytes"] <= 257,
                "invalid_utf8_chunk",
            )
            data.extend(part)
            cursor = chunk.get("next_cursor")
            if chunk["complete"] is True:
                require(
                    cursor is None and len(data) == descriptor["original_utf8_bytes"],
                    "invalid_read_length",
                )
                require(
                    "sha256:" + sha256(data).hexdigest() == descriptor["evidence_text_sha256"],
                    "digest_mismatch",
                )
                return {"evidence": descriptor, "text": data.decode()}
            require(
                chunk["complete"] is False and isinstance(cursor, str) and bool(cursor),
                "invalid_read_cursor",
            )
            request = {"cursor": cursor}
        raise Failure("too_many_chunks")

    async def authorized(self, sources: list[Row]) -> list[Row]:
        """Only browse the caller's explicit Source/Publication pairs."""
        rows: list[Row] = []
        for source in sources:
            scope = {key: source[key] for key in ("source_id", "publication_id")}
            count = 0
            async for page in self.pages("browse_source_evidence_v1", scope):
                require(all(page["source"][k] == source[k] for k in LINEAGE), "wrong_publication")
                (entry,) = page["entries"]
                descriptor = entry["evidence"]
                require(all(descriptor[k] == source[k] for k in LINEAGE), "wrong_source")
                count += 1
                require(
                    descriptor["locator"] == {"kind": "page", "start": count, "end": count},
                    "wrong_page",
                )
                rows.append(await self.read(descriptor))
            require(count == source["evidence_count"], "missing_evidence")
        return rows


async def collect(
    command: Path,
    db: Path,
    expected: dict[str, tuple[str, ...]],
    *,
    allowed: list[Row] | Literal["discover"],
) -> tuple[list[Row], list[Row]]:
    params = StdioServerParameters(
        command=str(command),
        args=["--db", str(db), "mcp", "--allowed-root", str(db.parent)],
        cwd=db.parent,
        env=local_env(db),
    )
    with open(os.devnull, "w") as errlog:
        async with (
            stdio_client(params, errlog=errlog) as streams,
            ClientSession(*streams) as session,
        ):
            await session.initialize()
            reader = Reader(session)
            if allowed == "discover":
                # Only the owner of this fresh synthetic library can enumerate the catalog.
                allowed = []
                async for page in reader.pages("list_sources_v1", {}):
                    (source,) = page["sources"]
                    allowed.append(source)
            require(
                len(allowed) == len(expected) and {s["run_id"] for s in allowed} == set(expected),
                "unexpected_sources",
            )
            rows = await reader.authorized(allowed)
    require(len(rows) == sum(map(len, expected.values())), "incomplete_scope")
    for row in rows:
        evidence = row["evidence"]
        page_number: int = evidence["locator"]["start"]
        require(row["text"] == expected[evidence["run_id"]][page_number - 1], "wrong_pdf_text")
    return allowed, rows


def verify_scope(result: Row, rows: list[Row], overlaps: list[str]) -> None:
    scope = result["scope"]
    require(
        result["schema_version"] == "mke.revisit.v1"
        and bool(result["limitations"])
        and scope["scanned"] == len(rows)
        and scope["sources"] == len({row["evidence"]["source_id"] for row in rows})
        and scope["utf8_bytes"] == sum(len(row["text"].encode()) for row in rows)
        and bool(scope["snapshot"]),
        "wrong_scope",
    )
    require(
        result["available"] == result["returned"] == len(overlaps)
        and result["next_offset"] is None
        and [item["overlap"] for item in result["candidates"]] == overlaps,
        "wrong_ranking",
    )
    for item in result["candidates"]:
        (row,) = [r for r in rows if r["evidence"] == item["evidence"]]
        text = row["text"]
        require(
            item["start"] == text.index(item["overlap"])
            and item["overlap"] in item["excerpt"] in text
            and item["query_hit"] is (QUERY in text),
            "wrong_candidate",
        )


async def run(command: Path, root: Path) -> Row:
    from mke.revisit import compare

    require(command.is_absolute() and root.is_absolute(), "absolute_paths_required")
    require(command.is_file() and os.access(command, os.X_OK), "invalid_executable")
    try:
        root.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Failure("work_dir_exists") from None
    db = root / "library.sqlite"
    guide = ingest(command, db, "guide.pdf", GUIDE)
    cafe = ingest(command, db, "cafe.pdf", CAFE)
    initial: dict[str, tuple[str, ...]] = {guide: GUIDE, cafe: CAFE}
    grants, rows = await collect(command, db, initial, allowed="discover")
    original, start, end = select(rows)
    require(
        original["evidence"]["run_id"] == guide
        and original["evidence"]["locator"]["start"] == 2
        and len(original["text"][:start].encode()) > 2048,
        "wrong_anchor",
    )

    # Independently select via the installed CLI and carry its note across the restart.
    literal = cli(command, db, "revisit", "--all-active", "--literal", QUERY)
    require(
        literal.get("schema_version") == "mke.literal.v1"
        and literal["query"] == QUERY
        and literal["available"] == len(literal["hits"]) == 2,
        "wrong_literal_result",
    )
    (selection,) = [h for h in literal["hits"] if h["evidence"] == original["evidence"]]
    require(
        (selection["text"], selection["start"], selection["end"]) == (LINE, start, end)
        and bool(selection["reference"])
        and selection["reference"] in selection["note"],
        "wrong_cli_selection",
    )

    def reopen(*scope: str) -> Row:
        return cli(command, db, "revisit", *scope, "--reference", "-", note=selection["note"])

    def revisit(active: list[Row], **options: Any) -> Row:
        return compare(
            original=original, active=active, query=QUERY, start=start, end=end, **options
        )

    before = revisit(rows)
    verify_scope(before, rows, ["可自动", QUERY])
    require(
        before["original"]
        == {
            "evidence": original["evidence"],
            "query": QUERY,
            "start": start,
            "end": end,
            "text": LINE,
            "verification": "text_digest_verified",
            "state": "active",
        },
        "wrong_original",
    )

    require(reopen("--all-active") == before, "cli_baseline_mismatch")

    # A new owner reads today's active set. The separately authorized note stays fixed.
    notice = ingest(command, db, "notice.pdf", NOTICE)
    _, current = await collect(command, db, {**initial, notice: NOTICE}, allowed="discover")
    after = revisit(current)
    verify_scope(after, current, ["恢复可租", "可自动", QUERY])
    hit = after["candidates"][0]
    require(
        hit["evidence"]["run_id"] == notice
        and hit["query_hit"] is False
        and after["original"] == before["original"]
        and after["scope"]["snapshot"] != before["scope"]["snapshot"],
        "notice_not_found",
    )

    require(reopen("--all-active") == after, "cli_reopen_mismatch")

    # Reopen only the original grants. Never enumerate or browse the excluded Source here.
    _, restricted = await collect(command, db, initial, allowed=grants)
    narrowed = revisit(restricted)
    verify_scope(narrowed, restricted, ["可自动", QUERY])
    scope_args = [arg for s in grants for arg in ("--source-id", s["source_id"])]
    require(narrowed == before == reopen(*scope_args), "excluded_source_changed_result")
    empty = revisit([])
    verify_scope(empty, [], [])
    require(empty["original"]["state"] == "historical_only", "empty_scope_broadened")

    page = revisit(current, limit=2)
    require(
        page["candidates"] == after["candidates"][:2] and page["next_offset"] == 2,
        "wrong_first_page",
    )
    cursor = {"offset": page["next_offset"], "snapshot": page["scope"]["snapshot"]}
    tail = revisit(current, **cursor)
    require(
        tail["candidates"] == after["candidates"][2:] and tail["next_offset"] is None,
        "wrong_continuation",
    )
    # Offset 1 is valid in both scopes, so a bad offset cannot mask a stale snapshot.
    require(
        revisit(restricted, offset=1, snapshot=narrowed["scope"]["snapshot"])["returned"] == 1,
        "restricted_continuation_failed",
    )
    try:
        revisit(restricted, offset=1, snapshot=after["scope"]["snapshot"])
    except ValueError:
        pass
    else:
        raise Failure("stale_snapshot_accepted")

    # Change a non-anchor record without changing its UTF-8 byte count.
    (item,) = [row for row in current if row["evidence"] == hit["evidence"]]
    changed = {**item, "text": item["text"].replace("南仓", "北仓")}
    try:
        revisit([changed])
    except ValueError:
        pass
    else:
        raise Failure("altered_text_accepted")
    return {
        "schema_version": "mke.revisit_mcp_consumer.v1",
        "status": "passed",
        "original_page": original["evidence"]["locator"]["start"],
        "scanned": [r["scope"]["scanned"] for r in (before, after, narrowed, empty)],
        "available": [r["available"] for r in (before, after, narrowed, empty)],
        "late_query_hit": hit["query_hit"],
        "late_overlap": hit["overlap"],
        "restricted_equals_before": True,
        "cli_matches": True,
    }


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Failure("invalid_arguments")


def main() -> int:
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mke-bin", type=Path, required=True)
    parser.add_argument(
        "--work-dir", type=Path, required=True, help="new synthetic library directory"
    )
    try:
        args = parser.parse_args()
        result = asyncio.run(asyncio.wait_for(run(args.mke_bin, args.work_dir), timeout=60))
    except Exception as exc:
        code = str(exc) if isinstance(exc, Failure) else "consumer_failed"
        print(json.dumps({"status": "failed", "code": code}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
