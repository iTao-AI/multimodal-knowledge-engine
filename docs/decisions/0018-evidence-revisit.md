# ADR-0018 · Reopen a quotation under current local authorization

Status — accepted for the local checkout, 2026-12-30.

## Decision

Use a separate literal operation and a single pure comparison import. Keep the owner-selected
[ranked retrieval strategy](0008-cjk-active-scan-retrieval-strategy.md) and the existing native
tools intact. The comparison input is an independently authorized quotation and an explicit
sequence of active Evidence. Only its caller can establish the grants. An empty sequence is
empty. The pure function verifies each supplied text and derives all ranks, counts and
snapshot identity from these arguments. The selection may point into historical text.

Use the existing SQLite read-only opening and a fresh consistent transaction per local read.
Apply the operator's Source filter before graph validation and materialization. Check the
[Publication graph](0009-versioned-evidence-provenance-contract.md) and enforce bounds.
A separate lookup by exact Evidence ID can resolve one already published historical Run of
a permitted Source. Check its ownership, revision, Run state, counts and asset digest. Never
admit that row to normal retrieval or to the candidate set through the historical lookup.

An exact overlap is a match hint. It can omit a negation or a condition. The suggested
quotation expands around the hint to sentence boundaries before offering a copy action.
A clipped preview requires explicit selection. Preserve a hand-selected range on every
subsequent read, even if a different range would now be suggested. If an active candidate
moves outside the displayed group, require a new selection. Never fill that slot silently.

A portable plain-text note contains a local reference. Its check binds the resolved database
location, internal Library ID, public leaf label, exact native descriptor, query and Unicode
range. Recompute from stored Evidence on each read. The check detects mismatches. It provides
neither permission nor proof of authorship. There is no durable note registry, signing key,
retained PDF or new database authority. Moving the Library invalidates references.

The optional browser session binds a random route on a temporary IPv4 loopback port and
requires the expected Host and same-origin JSON POST. The operator controls database, Source
scope and permitted original directory at process start. A browser cannot set them. The
reader rechecks byte identity under the directory handle before rendering a full page to PNG
using the [existing adapter](0004-pymupdf-pdf-intake-adapter.md). No raw-file route exists.
Serial reads and bounded output keep this separate from any future hosted API. The compiled
Viewer continues to read an export snapshot.

## Consequences

A changed file normally becomes another Source, including when the leaf name matches.
Ingesting the same asset again can advance its Publication. The original can be unavailable
even when its exact text remains readable. Graphic-only changes, omitted pages and paraphrases
need human inspection. There is no claim about semantic completeness or which edition applies.
The operator pays for bounded rescans and fingerprint checks at read time.

Stop the reader and return to the previous CLI to roll back. There is no migration or copy
to remove. Existing notes still contain readable quotations. Only a compatible reader can
resolve their tokens. See [usage and verification](../how-to/revisit-evidence.md).

## Multiple references in one plain note

The local [whole-note operation](../reference/cli.md#whole-note) makes one bounded read
of the authorized current set and exact permitted historical anchors. Reuse comparison
results for identical codes inside that read only. Keep occurrences, including gaps, in
writer order. Recompute each bound citation from stored Evidence before checking nearby
quotation markup. A discrepancy permits inspection of the separately resolved passage
but cannot pass the existing single-reference validator.

Use the same comparison and continuation rules for each occurrence. A note-level coverage
count never implies that original files have been seen or that an instruction still applies.
The per-page badge describes that file's match against its own ingest fingerprint.
Keep incoming prose and draft text out of result payloads, history state and service logs.
Only the operator's current writing and selected citations enter a reviewed outgoing note.
The browser holds the draft in memory. There is no new storage, identity or permission grant.
Previous readers can open the individual copied citations separately.
