"""Closed CLI response contracts. Keep native Evidence descriptors unchanged."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, RootModel, model_validator

from mke.interfaces.mcp_schemas import EvidenceDescriptorV1, Fingerprint
from mke.revisit import MAX_BYTES, MAX_QUERY, MAX_RECORDS, MAX_SELECTION


class _Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Scope(_Closed):
    snapshot: Fingerprint
    sources: int = Field(ge=0, le=MAX_RECORDS)
    scanned: int = Field(ge=0, le=MAX_RECORDS)
    utf8_bytes: int = Field(ge=0, le=MAX_BYTES)
    max_records: int = Field(ge=MAX_RECORDS, le=MAX_RECORDS)
    max_bytes: int = Field(ge=MAX_BYTES, le=MAX_BYTES)


class Selection(_Closed):
    evidence: EvidenceDescriptorV1
    query: str = Field(min_length=1, max_length=MAX_QUERY)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=MAX_SELECTION)

    @model_validator(mode="after")
    def exact_length(self) -> Self:
        if self.end - self.start != len(self.text):
            raise ValueError("invalid selection length")
        return self


class Hit(Selection):
    name: str
    reference: str = Field(pattern=r"^mke1\.[A-Za-z0-9_-]+$")
    note: str
    requires_selection: bool


class Original(Selection):
    state: Literal["active", "historical_only"]
    verification: Literal["text_digest_verified"]


class Quotation(_Closed):
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=MAX_SELECTION)


class Candidate(_Closed):
    quotation: Quotation | None
    evidence: EvidenceDescriptorV1
    start: int = Field(ge=0)
    overlap: str = Field(min_length=1, max_length=MAX_SELECTION)
    basis: Literal["selection", "query"]
    query_hit: bool
    excerpt: str = Field(max_length=MAX_SELECTION + 112)


class _Page(_Closed):
    scope: Scope
    returned: int = Field(ge=0, le=10)
    available: int = Field(ge=0, le=MAX_RECORDS)
    next_offset: int | None = Field(gt=0)
    limitations: list[str] = Field(min_length=1)

    def check_page(self, count: int) -> Self:
        if (
            count != self.returned
            or not count <= self.available <= self.scope.scanned
            or self.scope.sources > self.scope.scanned
            or (self.next_offset is not None and not 0 < count <= self.next_offset < self.available)
        ):
            raise ValueError("inconsistent result counts")
        return self


class LiteralResult(_Page):
    schema_version: Literal["mke.literal.v1"]
    query: str
    hits: list[Hit]

    @model_validator(mode="after")
    def check_hits(self) -> Self:
        for hit in self.hits:
            if (
                hit.query != self.query
                or hit.query not in hit.text
                or (not hit.requires_selection and not hit.note.endswith(hit.reference))
                or (hit.requires_selection and bool(hit.note))
            ):
                raise ValueError("missing literal match")
        return self.check_page(len(self.hits))


class SelectionContext(_Closed):
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=MAX_SELECTION + 192)
    omitted_before: bool
    omitted_after: bool
    clipped: bool
    clipped_before: bool
    clipped_after: bool


class Comparison(_Page):
    selection_context: SelectionContext
    schema_version: Literal["mke.revisit.v1"]
    original: Original
    candidates: list[Candidate]

    @model_validator(mode="after")
    def check_overlaps(self) -> Self:
        c, o = self.selection_context, self.original
        if (
            not c.start <= o.start < o.end <= c.end
            or c.end - c.start != len(c.text)
            or c.text[o.start - c.start : o.end - c.start] != o.text
            or c.omitted_before != (c.start < o.start)
            or c.omitted_after != (c.end > o.end)
        ):
            raise ValueError("selection outside context")
        for item in self.candidates:
            quote = item.quotation
            if quote is not None:
                rel = item.start - quote.start
                if (
                    quote.end - quote.start != len(quote.text)
                    or rel < 0
                    or quote.text[rel : rel + len(item.overlap)] != item.overlap
                ):
                    raise ValueError("quotation does not contain the match")
            basis = self.original.query if item.basis == "query" else self.original.text
            if item.overlap not in item.excerpt or item.overlap not in basis:
                raise ValueError("unverifiable overlap")
        return self.check_page(len(self.candidates))


class RevisitError(_Closed):
    ok: Literal[False]
    problem: Literal["scope_too_large", "revisit_unavailable"]
    cause: Literal["reader limits exceeded", "cannot verify scope or selection"]
    active_publication_impact: Literal["unchanged"]
    next_step: Literal["narrow_source_scope", "check_scope_and_restart_read"]


class RevisitResponse(RootModel[LiteralResult | Comparison | RevisitError]):
    pass


class NoteCandidate(Candidate):
    name: str
    reference: str
    note: str


class _Occurrence(_Closed):
    position: int = Field(ge=1)
    line: int = Field(ge=1)


class Unavailable(_Occurrence):
    status: Literal["unavailable"]


class Resolved(_Occurrence):
    status: Literal["resolved"]
    duplicate_of: int | None
    presentation: Literal["exact", "mismatch", "unverified"]
    citation: Hit
    selection_context: SelectionContext
    state: Literal["active", "historical_only"]
    snapshot: Fingerprint
    candidates: list[NoteCandidate] = Field(max_length=2)
    available: int = Field(ge=0, le=MAX_RECORDS)
    next_offset: int | None


class NoteResult(_Closed):
    schema_version: Literal["mke.note.v1"]
    single: bool
    total: int = Field(ge=0, le=16)
    resolved: int
    needs_attention: int
    items: list[Resolved | Unavailable]
    boundary: Literal["selected_sources", "all_active"]
    scope: Scope
    max_bytes: Literal[65536]
    max_occurrences: Literal[16]
    limitations: list[str]

    @model_validator(mode="after")
    def coverage(self) -> Self:
        rows = [item for item in self.items if isinstance(item, Resolved)]
        if (
            self.total != len(self.items)
            or self.resolved != len(rows)
            or any(item.position != i for i, item in enumerate(self.items, 1))
            or self.needs_attention
            != self.total - len(rows) + sum(r.presentation == "mismatch" for r in rows)
        ):
            raise ValueError("inconsistent note coverage")
        for row in rows:
            if (
                len(row.candidates) != min(2, row.available)
                or row.next_offset != (2 if row.available > 2 else None)
                or not row.citation.note.endswith(row.citation.reference)
            ):
                raise ValueError("invalid note item")
        return self
