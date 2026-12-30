"""Public, I/O-free comparison of explicitly supplied, authorized Evidence."""

from __future__ import annotations

import json
import re
from collections import deque
from collections.abc import Sequence
from hashlib import sha256
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from mke.domain.evidence_access import EvidenceDescriptor

MAX_RECORDS = 2000
MAX_BYTES = 8 * 1024 * 1024
MAX_TEXT = 256 * 1024
MAX_QUERY = 128
MAX_SELECTION = 512


class _Fields(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_max_length=128)


class _Locator(_Fields):
    kind: Literal["page", "timestamp_ms"]
    start: int
    end: int


class _Citation(_Fields):
    evidence_id: str
    source_id: str
    content_fingerprint: str
    publication_id: str
    publication_revision: int
    run_id: str
    locator: _Locator
    evidence_text_sha256: str
    original_utf8_bytes: int


class Record(_Fields):
    evidence: _Citation
    text: str = Field(max_length=MAX_TEXT)

    @classmethod
    def verified(cls, raw: object) -> Record:
        try:
            record = cls.model_validate(raw)
            desc = record.evidence
            EvidenceDescriptor(
                **desc.model_dump(exclude={"locator"}),
                locator_kind=desc.locator.kind,
                locator_start=desc.locator.start,
                locator_end=desc.locator.end,
            )
            data = record.text.encode()
            if (
                len(data) == desc.original_utf8_bytes <= MAX_TEXT
                and desc.evidence_text_sha256 == "sha256:" + sha256(data).hexdigest()
            ):
                return record
        except (ValidationError, ValueError, TypeError):
            pass
        raise ValueError("invalid Evidence or text digest")


def digest(value: object) -> str:
    return (
        "sha256:"
        + sha256(
            json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
    )


# A physical line break inside a sentence need not be a linguistic boundary.
# Include closing quotation marks and stop at the matched terminator itself.
_BOUNDARY = re.compile(r"""(?:[。！？!?]+|\.(?=\s|$))[”’」』）》】"']*|\n[ \t\r]*\n+""")


def _sentence_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    """Find structural boundaries only. Preserve the original code point range."""
    left, right = 0, len(text)
    for boundary in _BOUNDARY.finditer(text):
        if boundary.end() <= start:
            left = boundary.end()
        elif boundary.end() >= end:
            right = boundary.end()
            break
    while left < start and text[left].isspace():
        left += 1
    while right > end and text[right - 1].isspace():
        right -= 1
    return left, right


def selection_context(text: str, start: int, end: int) -> dict[str, Any]:
    """Describe omitted text separately, without changing a user's selection."""
    if not (
        type(start) is int
        and type(end) is int
        and 0 <= start < end <= len(text)
        and end - start <= MAX_SELECTION
    ):
        raise ValueError("invalid selection")
    left, right = _sentence_bounds(text, start, end)
    clipped = right - left > MAX_SELECTION
    begin = max(left, start - 96) if clipped else left
    stop = min(right, end + 96) if clipped else right
    return dict(
        start=begin,
        end=stop,
        text=text[begin:stop],
        omitted_before=left < start,
        omitted_after=right > end,
        clipped=begin > left or stop < right,
        clipped_before=begin > left,
        clipped_after=stop < right,
    )


def quotation(text: str, start: int, end: int) -> dict[str, Any] | None:
    """Expand an exact match to a sentence span. Never promote a clipped preview."""
    left, right = _sentence_bounds(text, start, end)
    if right - left > MAX_SELECTION:
        return None
    return {"start": left, "end": right, "text": text[left:right]}


class _Selection:
    """Suffix automaton for a bounded quotation, reused across all pages.

    Each state records the longest represented slice, its longest proper suffix
    in another state, and transitions. A scan follows suffix links on mismatch,
    so repeated text and whitespace need no quadratic alignment matrix.
    """

    def __init__(self, line: str) -> None:
        self.edges: list[dict[str, int]] = [{}]
        self.link = [-1]
        self.length = [0]
        last = 0
        for char in line:
            current = len(self.edges)
            self.edges.append({})
            self.length.append(self.length[last] + 1)
            self.link.append(0)
            parent = last
            last = current
            while parent >= 0 and char not in self.edges[parent]:
                self.edges[parent][char] = current
                parent = self.link[parent]
            if parent < 0:
                continue
            target = self.edges[parent][char]
            if self.length[parent] + 1 == self.length[target]:
                self.link[current] = target
                continue
            clone = len(self.edges)
            self.edges.append(self.edges[target].copy())
            self.length.append(self.length[parent] + 1)
            self.link.append(self.link[target])
            while parent >= 0 and self.edges[parent].get(char) == target:
                self.edges[parent][char] = clone
                parent = self.link[parent]
            self.link[target] = self.link[current] = clone

    def overlap(self, text: str) -> str:
        """Longest exact slice with three letters/digits, earliest in the other text."""
        recent: deque[int] = deque(maxlen=3)
        state = length = best = end = 0
        for i, char in enumerate(text):
            if char.isalnum():
                recent.append(i)
            while state and char not in self.edges[state]:
                state = self.link[state]
                length = self.length[state]
            state = self.edges[state].get(char, 0)
            length = length + 1 if state else 0
            if length > best and len(recent) == 3 and recent[0] > i - length:
                best, end = length, i + 1
        return text[end - best : end]


def _wording(phrase: str) -> str:
    return "".join(c for c in phrase if c.isalnum()).casefold()


def compare(
    *,
    original: dict[str, Any],
    active: Sequence[dict[str, Any]],
    query: str,
    start: int,
    end: int,
    limit: int = 6,
    offset: int = 0,
    snapshot: str | None = None,
) -> dict[str, Any]:
    """Caller authorizes original separately and supplies only verified active rows.

    Offsets in the original text are half-open Python Unicode code point indices.
    Pass the returned scope.snapshot with next_offset for continuation.
    """
    anchor = Record.verified(original)
    if not (
        type(query) is str
        and query.strip()
        and len(query) <= MAX_QUERY
        and type(start) is int
        and type(end) is int
        and 0 <= start < end <= len(anchor.text)
        and end - start <= MAX_SELECTION
        and anchor.text[start:end].strip()
        and type(limit) is int
        and 1 <= limit <= 10
        and type(offset) is int
        and offset >= 0
        and isinstance(active, (tuple, list))
        and len(active) <= MAX_RECORDS
    ):
        raise ValueError("invalid selection or scope")
    chosen = anchor.text[start:end]
    rows: dict[str, Record] = {}
    editions: dict[str, tuple[str, int, str, str]] = {}
    total = 0
    for raw in active:
        row = Record.verified(raw)
        d = row.evidence
        total += d.original_utf8_bytes
        edition = (d.publication_id, d.publication_revision, d.run_id, d.content_fingerprint)
        if (
            total > MAX_BYTES
            or d.evidence_id in rows
            or editions.setdefault(d.source_id, edition) != edition
            or (d.evidence_id == anchor.evidence.evidence_id and row != anchor)
        ):
            raise ValueError("inconsistent or oversized scope")
        rows[d.evidence_id] = row
    identity = digest(
        [
            "mke.revisit.v1",
            anchor.evidence.model_dump(),
            query,
            start,
            end,
            [rows[k].evidence.model_dump() for k in sorted(rows)],
        ]
    )
    if (offset or snapshot is not None) and snapshot != identity:
        raise ValueError("comparison changed")
    selection = _Selection(chosen)
    found: list[dict[str, Any]] = []
    for key in sorted(rows):
        if key == anchor.evidence.evidence_id:
            continue
        entry = rows[key]
        shared = selection.overlap(entry.text)
        literal = query in entry.text
        if not (shared or literal):
            continue
        basis = "selection" if shared else "query"
        shared = shared or query
        pos = entry.text.index(shared)
        found.append(
            dict(
                evidence=entry.evidence.model_dump(),
                overlap=shared,
                basis=basis,
                quotation=quotation(entry.text, pos, pos + len(shared)),
                query_hit=literal,
                excerpt=entry.text[max(0, pos - 48) : pos + len(shared) + 64],
                start=pos,
            )
        )
    found.sort(
        key=lambda item: (
            -len(_wording(item["overlap"])),
            -len(item["overlap"]),
            item["evidence"]["content_fingerprint"],
            item["evidence"]["locator"]["start"],
        )
    )
    first: list[dict[str, Any]] = []
    repeats: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in found:
        phrase = _wording(item["overlap"])
        (repeats if phrase in seen else first).append(item)
        seen.add(phrase)
    if offset and offset >= len(found):
        raise ValueError("invalid continuation")
    page = (first + repeats)[offset : offset + limit]
    return {
        "schema_version": "mke.revisit.v1",
        "selection_context": selection_context(anchor.text, start, end),
        "original": dict(
            evidence=anchor.evidence.model_dump(),
            text=chosen,
            query=query,
            start=start,
            end=end,
            verification="text_digest_verified",
            state="active" if anchor.evidence.evidence_id in rows else "historical_only",
        ),
        "scope": dict(
            snapshot=identity,
            scanned=len(rows),
            sources=len(editions),
            utf8_bytes=total,
            max_records=MAX_RECORDS,
            max_bytes=MAX_BYTES,
        ),
        "candidates": page,
        "available": len(found),
        "returned": len(page),
        "next_offset": offset + limit if offset + limit < len(found) else None,
        "limitations": [
            "supplied_evidence_only",
            "no_graphics_or_original_verification",
            "paraphrases_may_be_missed",
            "no_validity_verdict",
        ],
    }
