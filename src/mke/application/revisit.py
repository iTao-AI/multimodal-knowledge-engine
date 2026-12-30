"""Local citation creation and revalidation over a single permitted snapshot."""

from __future__ import annotations

import base64
import re
import sqlite3
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field

from mke.adapters.sqlite import SQLiteStore
from mke.revisit import (
    MAX_BYTES,
    MAX_QUERY,
    MAX_RECORDS,
    MAX_SELECTION,
    Record,
    compare,
    digest,
    quotation,
    selection_context,
)


class _Anchor(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: str = Field(min_length=1, max_length=128)
    q: str = Field(min_length=1, max_length=MAX_QUERY)
    a: int = Field(ge=0)
    b: int = Field(gt=0)
    check: str = Field(max_length=64)
    preview: bool = False

    def token(self) -> str:
        return "mke1." + base64.urlsafe_b64encode(
            self.model_dump_json(exclude_defaults=True).encode()
        ).decode().rstrip("=")

    @classmethod
    def parse(cls, note: str) -> Self:
        if not 0 < len(note) <= 4096:
            raise ValueError("invalid reference")
        token = note.rstrip("\r\n").rsplit("\n", 1)[-1]
        if not re.fullmatch(r"mke1\.[\w-]{1,2048}", token, re.ASCII):
            raise ValueError("invalid reference")
        data = base64.urlsafe_b64decode(token[5:] + "===")
        return cls.model_validate_json(data)


@dataclass(frozen=True)
class Page:
    name: str
    record: Record

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> Self:
        text = r["text"]
        data = text.encode()
        name = r["display_name"].replace("\\", "/").split("/")[-1]
        name = "".join(c for c in name if c.isprintable())[:200] or "Source"
        return cls(
            name,
            Record.verified(
                {
                    "text": text,
                    "evidence": {
                        "source_id": r["source_id"],
                        "publication_id": r["publication_id"],
                        "publication_revision": r["revision"],
                        "run_id": r["run_id"],
                        "content_fingerprint": "sha256:" + r["sha256"],
                        "evidence_id": r["evidence_id"],
                        "locator": {
                            "kind": r["locator_kind"],
                            "start": r["locator_start"],
                            "end": r["locator_end"],
                        },
                        "evidence_text_sha256": "sha256:" + sha256(data).hexdigest(),
                        "original_utf8_bytes": len(data),
                    },
                }
            ),
        )

    def citation(
        self, binding: str, query: str, start: int, end: int, *, preview: bool = False
    ) -> dict[str, Any]:
        d = self.record.evidence
        text = self.record.text[start:end]
        if not (
            0 <= start < end <= len(self.record.text)
            and end - start <= MAX_SELECTION
            and text.strip()
            and query.strip()
            and len(query) <= MAX_QUERY
        ):
            raise ValueError("invalid selection")
        if preview:
            binding = digest(["preview", binding])
        check = digest([binding, self.name, d.model_dump(), query, start, end])[7:]
        token = _Anchor(
            id=d.evidence_id, q=query, a=start, b=end, check=check, preview=preview
        ).token()
        loc = d.locator
        place = f"第 {loc.start} 页" if loc.kind == "page" else f"{loc.start}–{loc.end} ms"
        context = selection_context(self.record.text, start, end)
        before = "…" if context["omitted_before"] else ""
        after = "…" if context["omitted_after"] else ""
        label = "【句中节选】" if before or after else ""
        note = (
            f"{label}{before}「{text}」{after}\n"
            f"{self.name} · {place} · {d.content_fingerprint[7:19]}"
            f" · r{d.publication_revision}\n{token}"
        )
        return dict(
            reference=token,
            note="" if preview else note,
            requires_selection=preview,
            text=text,
            query=query,
            start=start,
            end=end,
            evidence=d.model_dump(),
            name=self.name,
        )

    def match(self, binding: str, query: str, *, phrase: str | None = None) -> dict[str, Any]:
        text = self.record.text
        match = phrase if phrase is not None else query
        pos = text.index(match)
        sentence = quotation(text, pos, pos + len(match))
        if sentence is not None:
            return self.citation(binding, query, sentence["start"], sentence["end"])
        # Navigation only. A preview has no copyable note and cannot seed comparison.
        left = max(0, pos - (MAX_SELECTION - len(match)) // 2)
        return self.citation(
            binding, query, left, min(len(text), left + MAX_SELECTION), preview=True
        )


@dataclass
class Reading:
    binding: str
    pages: dict[str, Page]
    original: Page | None
    citation: dict[str, Any] | None

    @classmethod
    def load(
        cls, db: Path, *, source_ids: tuple[str, ...] | None, reference: str | None = None
    ) -> Self:
        anchor = _Anchor.parse(reference) if reference is not None else None
        reading, saved = cls.snapshot(db, source_ids, (anchor.id,) if anchor else ())
        if anchor is None or reference is None:
            return reading
        return reading.resolve(saved, anchor, reference)

    @classmethod
    def snapshot(
        cls, db: Path, source_ids: tuple[str, ...] | None, anchors: tuple[str, ...]
    ) -> tuple[Self, dict[str, sqlite3.Row]]:
        path = db.resolve(strict=True)
        store = SQLiteStore.open_read_only_export(path)
        try:
            library, rows, saved = store.revisit_rows(source_ids, anchors)
        finally:
            store.close()
        binding = digest(["mke1", str(path), library])
        pages = {row["evidence_id"]: Page.from_row(row) for row in rows}
        return cls(binding, pages, None, None), saved

    def resolve(self, saved: dict[str, sqlite3.Row], anchor: _Anchor, reference: str) -> Self:
        if anchor.id not in saved:
            raise ValueError("citation unavailable")
        original = Page.from_row(saved[anchor.id])
        citation = original.citation(
            self.binding, anchor.q, anchor.a, anchor.b, preview=anchor.preview
        )
        forms = [citation["reference"]]
        if not anchor.preview:
            forms.extend(_presentations(citation))
        if reference.rstrip("\r\n").replace("\r\n", "\n") not in forms:
            raise ValueError("citation mismatch")
        return type(self)(self.binding, self.pages, original, citation)

    @property
    def edition(self) -> str:
        return digest([p.record.evidence.model_dump() for p in self.pages.values()])

    def scope(self, snapshot: str) -> dict[str, Any]:
        descriptors = [p.record.evidence for p in self.pages.values()]
        return dict(
            snapshot=snapshot,
            scanned=len(descriptors),
            sources=len({d.source_id for d in descriptors}),
            utf8_bytes=sum(d.original_utf8_bytes for d in descriptors),
            max_records=MAX_RECORDS,
            max_bytes=MAX_BYTES,
        )

    def literal(
        self, query: str, *, offset: int = 0, limit: int = 6, snapshot: str | None = None
    ) -> dict[str, Any]:
        if not (query.strip() and len(query) <= MAX_QUERY and 1 <= limit <= 10):
            raise ValueError("invalid query")
        scope_id = digest(
            ["literal", query, [p.record.evidence.model_dump() for p in self.pages.values()]]
        )
        matches = [p for p in self.pages.values() if query in p.record.text]
        if (offset != 0 and not 0 < offset < len(matches)) or (
            (offset or snapshot is not None) and scope_id != snapshot
        ):
            raise ValueError("invalid continuation")
        hits = [p.match(self.binding, query) for p in matches[offset : offset + limit]]
        return dict(
            schema_version="mke.literal.v1",
            query=query,
            scope=self.scope(scope_id),
            hits=hits,
            available=len(matches),
            returned=len(hits),
            next_offset=offset + limit if offset + limit < len(matches) else None,
            limitations=["stored_text_only", "unexamined_graphics", "no_absence_claim"],
        )

    def reopen(
        self, *, offset: int = 0, limit: int = 6, snapshot: str | None = None
    ) -> dict[str, Any]:
        if not self.citation or not self.original:
            raise ValueError("missing original")
        c = self.citation
        if c["requires_selection"]:
            raise ValueError("select an exact quotation first")
        result = compare(
            original=self.original.record.model_dump(),
            active=[p.record.model_dump() for p in self.pages.values()],
            query=c["query"],
            start=c["start"],
            end=c["end"],
            limit=limit,
            offset=offset,
            snapshot=snapshot,
        )
        return result


def _presentations(citation: dict[str, Any]) -> tuple[str, str]:
    # Legacy partial citations did not carry the visible omission markers.
    location = citation["note"].rsplit("\n", 2)[-2]
    legacy = f"「{citation['text']}」\n{location}\n{citation['reference']}"
    return citation["note"], legacy


MAX_NOTE_BYTES = 65536
MAX_OCCURRENCES = 16
# A copied locator with its entire code line missing also needs a place.
_MARKER = re.compile(
    r"mke[0-9]+\.|^.{1,200} · (?:第 [0-9]+ 页|[0-9]+–[0-9]+ ms) · "
    r"[0-9a-f]{12} · r[0-9]+[ \t]*$(?!\n[ \t]*mke[0-9]+\.)",
    re.MULTILINE,
)
_CODE = re.compile(r"mke1\.[A-Za-z0-9_-]*")


class NoteTooLarge(ValueError):
    pass


def _entry(reading: Reading) -> dict[str, Any]:
    result = reading.reopen(limit=2)
    for item in result["candidates"]:
        page = reading.pages[item["evidence"]["evidence_id"]]
        hit = page.match(reading.binding, result["original"]["query"], phrase=item["overlap"])
        item.update(name=page.name, reference=hit["reference"], note=hit["note"])
    return dict(
        status="resolved",
        citation=reading.citation,
        selection_context=result["selection_context"],
        state=result["original"]["state"],
        snapshot=result["scope"]["snapshot"],
        candidates=result["candidates"],
        available=result["available"],
        next_offset=result["next_offset"],
    )


def read_note(db: Path, text: str, *, source_ids: tuple[str, ...] | None) -> dict[str, Any]:
    """Index occurrences in paste order. Never return pasted prose, even on a mismatch."""
    if len(text.encode()) > MAX_NOTE_BYTES:
        raise NoteTooLarge
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    markers = list(_MARKER.finditer(text))
    if len(markers) > MAX_OCCURRENCES:
        raise NoteTooLarge
    tokens: list[str] = []
    anchors: dict[str, _Anchor] = {}
    for i, marker in enumerate(markers):
        # A clipped or unknown code must never absorb a following occurrence.
        stop = markers[i + 1].start() if i + 1 < len(markers) else len(text)
        match = _CODE.match(text, marker.start(), stop)
        token = match.group() if match else marker.group()
        tokens.append(token)
        try:
            anchor = _Anchor.parse(token)
        except ValueError:
            continue
        if not anchor.preview and anchor.token() == token:
            anchors[token] = anchor

    ids = tuple(dict.fromkeys(a.id for a in anchors.values()))
    reading, saved = Reading.snapshot(db, source_ids, ids)
    cache: dict[str, dict[str, Any]] = {}
    for token, anchor in anchors.items():
        try:
            resolved = reading.resolve(saved, anchor, token)
        except ValueError:
            continue
        cache[token] = _entry(resolved)

    first: dict[str, int] = {}
    items: list[dict[str, Any]] = []
    single = False
    previous = 0
    attention = 0
    for position, (marker, token) in enumerate(zip(markers, tokens, strict=True), 1):
        line = text.count("\n", 0, marker.start()) + 1
        item: dict[str, Any] = dict(position=position, line=line, status="unavailable")
        if token in cache:
            item.update(cache[token])
            earliest = first.setdefault(token, position)
            item["duplicate_of"] = earliest if earliest != position else None
            forms = _presentations(item["citation"])
            end = marker.start() + len(token)
            before = text[previous : marker.start()].rstrip()
            if text[previous:end].endswith(forms):
                item["presentation"] = "exact"
            elif "「" in before or " · r" in before or "」" in before:
                item["presentation"] = "mismatch"
                attention += 1
            else:
                item["presentation"] = "unverified"
            single = len(markers) == 1 and text.rstrip("\n") in (token, *forms)
        else:
            attention += 1
        previous = marker.start() + len(token)
        items.append(item)
    return dict(
        schema_version="mke.note.v1",
        single=single,
        total=len(items),
        resolved=sum(r["status"] == "resolved" for r in items),
        needs_attention=attention,
        items=items,
        boundary="selected_sources" if source_ids is not None else "all_active",
        scope=reading.scope(reading.edition),
        max_bytes=MAX_NOTE_BYTES,
        max_occurrences=MAX_OCCURRENCES,
        limitations=[
            "surrounding_text_unverified",
            "stored_text_only",
            "no_validity_verdict",
            "unexamined_graphics",
            "paraphrases_may_be_missed",
        ],
    )
