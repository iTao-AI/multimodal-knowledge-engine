# Public Contracts

## Deterministic Retrieval Order Evaluation

The deterministic retrieval order maintenance interface is internal evaluation authority, not a
new Search, Ask, CLI, or MCP product contract. Its revision-2 order preserves scores and allows
only tie reordering; default numeric evaluation remains strict-live. Canonical outputs are
atomic, no-replace, and one-shot. See the
[proof workflow](../how-to/run-deterministic-retrieval-order-proof.md).

These contracts are organized around one application service layer and project-owned DTOs. The
current implementation exposes the PDF and short-video CLI path plus a deterministic local product
proof needed to prove active Publication Search and Ask semantics across CLI-equivalent and MCP
contract paths.

## HTTP

The temporary `revisit --listen` browser session has a private loopback transport.
The following product API remains separate.

Status: planned. HTTP is not part of the current local CLI/MCP proof.

```text
POST /libraries
GET  /libraries
POST /libraries/{library_id}/sources
GET  /runs/{run_id}
POST /search
POST /ask
GET  /evidence/{evidence_id}
GET  /health
```

## CLI

Status:

| Command | Status | Notes |
|---|---|---|
| `mke --db <path> ingest <file>` | implemented in PR 2, extended in PR 4, D1, and D3-B protocol work | PyMuPDF text-layer PDF path and documented short MP4 fixture profile. Persists candidate Evidence, validates a RunManifest, and activates a Source Publication atomically. PDF and eligible transcript success include intake summaries. |
| `mke --db <path> sources list` | current source checkout | Active Source catalog with bounded authenticated pagination. |
| `mke --db <path> source browse <source_id> --publication-id <id>` | current source checkout | Ordered active page/timestamp Evidence and producing-Run coverage. |
| `mke --db <path> evidence read <evidence_id>` | current source checkout | Exact stored UTF-8 text with digest and citation lineage; automatic chunk traversal. |
| `mke --db <path> revisit` | current checkout | [Literal text and scoped comparison](cli.md#revisit) or an explicit temporary loopback reading session. |
| `mke --db <path> search <query>` | implemented in PR 2, extended in E3-F | Searches active Publication Evidence through the selected owner-startup strategy. |
| `mke --db <path> run get <run_id>` | implemented in PR 3, extended in D1 | Prints Run state, retry lineage, PDF intake summary when present, and append-only Run events. |
| `mke proof run` | implemented in D2 | Runs the deterministic product proof harness across CLI-equivalent application behavior and MCP contract behavior. |
| `mke proof transcript-smoke --fixture <short-mp4> -- <command> {input}` | implemented in D3-A | Proof-only trusted-local smoke for `LocalCommandTranscriptProvider`; not part of normal ingest and not exposed through MCP. |
| `mke proof transcription-run --fixture <short-spoken-mp4>` | implemented in D3-B PR 3 | Runs cache-only real ASR and validates published timestamp Evidence, Search, Ask, and the transcription intake report. |
| `mke demo --verify` | implemented in PR 3, extended in PR 4 | Compatibility-oriented deterministic offline PDF and short-video proof using temporary SQLite workspace and repository fixtures. |
| `mke --db <path> mcp --allowed-root <path>` | implemented in C1 | Runs a local stdio MCP server for Agent-facing ingest, Run inspection, and active Evidence Search. |
| `mke --db <path> ask <question>` | implemented in C2 | Returns deterministic evidence-only Ask output using active Publication Search. |
| `mke --db <path> ask <question> --source-id <id> --publication-id <id>` | current source checkout | One bounded first page of Evidence from the selected active Source; full scope/citations and truthful completeness, no Library fallback. |
| `mke transcription prepare --allow-model-download` | implemented in D3-B | Explicit exact-revision acquisition; no database or Run. |
| `mke transcription doctor` | implemented in D3-B | Read-only dependency, profile, language, and cache checks. |
| `mke eval retrieval-chinese --protocol <protocol.json>` | implemented in E3-A | Records the current FTS5 lexical baseline over isolated Chinese development/public-holdout corpora; no quality threshold or runtime promotion. |
| `mke eval retrieval-cjk-lexical --protocol <protocol.json> --candidate cjk-trigram-overlap-v1` | implemented in E3-B | Runs an off-default comparison-only CJK trigram-overlap candidate for compiled-empty queries; no runtime default, HTTP, UI, MCP, embedding, vector, hybrid, RRF, reranker, or query-rewrite change. |
| `mke eval retrieval-dense --protocol <protocol-lock.json> --candidate qwen3-embedding-0.6b-exact-v1` | implemented in E3-C PR 2 | Runs a cache-only comparison-only dense protocol with a committed development freeze and one holdout receipt; `e3d_status=eligible` is experiment eligibility only and `runtime_promotion_status=not_evaluated`. |
| `mke eval retrieval-hybrid-rrf --protocol <protocol-lock.json> --candidate cjk-active-scan-qwen3-rrf-v1` | implemented in E3-D | Runs a comparison-only rank-only RRF protocol over current lexical runtime observations and the E3-C dense artifact; valid-negative development keeps `holdout_status=not_observed` and `runtime_promotion_status=not_evaluated`. |
| `mke eval retrieval-relevance-gate --protocol <protocol-lock.json> --candidate cjk-relevance-gate-reranker-v1` | implemented in E3-E | Runs a comparison-only deterministic relevance gate and reranker protocol; holdout is observed only after an exclusive development freeze and `runtime_promotion_status=not_evaluated` remains fixed. |
| `mke retrieval doctor --strategy <strategy>` | implemented in E3-F | Read-only SQLite, active Publication, and required base FTS consistency inspection. |
| `mke retrieval rebuild --strategy <strategy>` | implemented in E3-F | Additional CJK projection no-op for active scan; base FTS rebuild returns stable not-supported. |
| `mke init` | planned | Workspace initialization after lifecycle proof. |
| `mke serve` | planned | Single-owner local process after CLI proof. |
| `mke library create` | planned | May be implicit in first CLI path. |

The PDF CLI uses a local SQLite database path supplied with `--db`. It does not expose a general
FTS query language: Search tokenizes user input into escaped terms before querying FTS5. The
`numeric-grouping-v1` preserves compact numeric tokens and adds a tokenizer-adjacent right-grouped
alternative for eligible standalone ASCII integers. E3-F adds the allowlisted
`--retrieval-strategy` owner-startup selector. `cjk-active-scan-overlap-v1` compiles once with the
numeric policy, keeps compiled non-empty queries on active FTS5, and scans active Evidence only
for eligible compiled-empty CJK queries. It is the default when the selector is omitted.
`numeric-grouping-v1` is the primary rollback and
`current` the lower-level rollback. Strategy changes require no migration or index rebuild. The
active strategy requires the existing `active_evidence_fts` projection for compiled non-empty
queries but adds no CJK projection. Doctor compares that base projection exactly with active
Publication Evidence before reporting ready. The explicit `mixed-cjk-fts-intent-v1` candidate
also uses that projection, preserves every compiled ASCII/numeric clause, and requires sufficient
CJK trigram overlap for compiled-nonempty mixed queries. It must be selected at owner startup;
it adds no request field or persistent projection. The
built-in PDF extractor uses PyMuPDF behind the adapter boundary and extracts text-layer page text
with `page.get_text("text", sort=True)`. Successful PDF ingest and Run inspection expose
`PdfIntakeReport` summary fields: total pages, extracted pages, empty pages, extracted characters,
page character counts, suspected scanned pages, extraction mode, and failure reason when present.
The normal PDF ingest path validates and persists a successful `PdfIntakeReport` in the same
SQLite transaction as Publication activation; a report insertion failure leaves the attempted Run
retryable and the active Publication unchanged.
The default video transcript adapter supports the documented short MP4 fixture profile with a
local `mke.video_transcript.v1` sidecar. D3-A adds a project-owned `TranscriptProvider` port and an
optional trusted-local `LocalCommandTranscriptProvider` that reads the same transcript JSON shape
from stdout, but normal ingest does not accept provider commands. The shared schema returns a
provider-neutral `ParsedVideoTranscript(media, segments, transcription_provenance | None)`.
Existing sidecars without `transcription` provenance remain compatible. First-party output must
provide complete faster-whisper provenance. D3-B adds explicit preparation, cache-only doctor and
ingest, and shared CLI/MCP runtime composition. OCR, scanned PDFs, bundled model weights, long
videos, page coordinates, tables, layout-aware chunking, hybrid
retrieval, rerank, and Unicode-aware retrieval are non-goals.

Video application preflight rejects missing, empty, non-MP4, and inputs larger than 100 MiB before
hashing, provider execution, or Run creation. Parsed output is limited to 15 minutes and 10,000
segments. Timestamp locators use integer milliseconds and each segment must end within the declared
media duration.

Recognized real-provider Manifests use the exact fingerprint grammar:

```text
faster-whisper-v1:<64 lowercase hexadecimal characters>
```

The digest covers canonical provider, model, model revision, library version, the actual device
and compute type resolved by CTranslate2, and requested language identity. Prefix-only, uppercase,
short, or version-mismatched values are rejected.

A successful real-provider activation exposes `TranscriptIntakeReport` fields through CLI ingest,
CLI `run get`, MCP `ingest_file`, and MCP `get_run`:

```text
provider
model
model_revision
library_version
device
compute_type
language
detected_language
media_duration_ms
transcription_duration_ms
segment_count
model_source
```

The MCP key is exactly `transcript_intake_report`. These fields contain no path, argv, stderr, or
cache location. The report, Publication, active FTS5 rows, Source active pointer, `published` Run
state, and publication event become visible atomically. A recognized faster-whisper Publication
cannot activate without a successful report; failed, rolled-back, or superseded Runs expose none.

CLI errors use a field-based contract:

```text
problem=<stable_problem_code> cause=<human_readable_cause> active_publication_impact=<impact> next_step=<operator_action>
```

For PDF ingest failures the current stable problem code is `pdf_ingest_failed`. For video ingest
failures the current stable problem code is `video_ingest_failed`. In both cases the active
Publication impact is `unchanged`.

CLI and MCP use the same typed `PublicError` payload with `ok=false`, `problem`, `cause`,
`active_publication_impact`, `next_step`, and optional `run_id`. Only exact stable causes are
allowlisted. Unknown exception text is replaced with
`operation failed; details were redacted`; public errors never expose paths, argv, stderr, cache
locations, endpoints, credentials, secrets, or stack traces.

First-party adapter exit mappings retain the complete project-owned
`problem`/`cause`/`next_step` triple through provider, application, CLI, and MCP boundaries.
Owner configuration failures occur before ingest and are reported as CLI usage errors. Explicit
language support is checked cache-only before CLI faster-whisper ingest creates a Run.

The real transcription proof report contains `status`, `run_state`, `evidence_count`,
`timestamp_evidence`, `search_keyword_matched`, `ask_status`, `transcript_intake_report`,
`environment`, `duration_ms`, and an optional stable `reason`. Its environment fields are limited
to public-safe platform and dependency versions. The proof never emits local paths, cache
locations, host identity, argv, secrets, or a complete transcript.

Ask validation failures use `invalid_question` for empty, overlong, or no-searchable-token
questions and `invalid_query` for invalid limits. Legacy strategies keep CJK-only Ask inputs
invalid. Under `cjk-active-scan-overlap-v1`, eligible compiled-empty CJK inputs can return
`evidence_found` or `insufficient_evidence`; punctuation-only and ineligible inputs remain invalid.
Under the default active-scan strategy, compiled non-empty mixed or numeric queries are FTS-only,
including zero-hit results. Under the explicit mixed-intent candidate, compiled-nonempty queries
still require the complete FTS `MATCH`; CJK intent then filters and ranks the matched set.
No jointly supported candidate returns `insufficient_evidence`, without discarding ASCII
constraints. Neither strategy adds a persistent CJK projection, dense/vector search, hybrid
retrieval, RRF, reranking, query rewrite, OCR, or request DTO.

## Scoped CLI Ask

The opt-in paired Source/active Publication route emits `mke.source_ask_response.v1`, one
canonical JSON object with `--json`. It composes one existing scoped Search snapshot and keeps
unscoped CLI/application Ask unchanged. Limit is integer 1–20/default 5; question is nonblank and
<=512 UTF-8 bytes. Supplying only one ID, or using `--limit` / `--json` without scope, is a usage
error. A successful zero-match packet remains scoped `insufficient_evidence`.

Success has `schema_version`, `ok`, `question`, `answer_status`, `scope`,
`authority_snapshot`, `evidence`, `selection`, `output` and `limitations`.
Scope is `mke.source_search_scope.v1`; each existing citation/excerpt/read descriptor agrees
with its Source, Publication/revision, producing Run and content fingerprint.
`evidence_found` indicates lexical matches, not verification of an answer or proposition.

`selection.mode=bounded_first_page` carries `status`, `returned` and `next_step`.
`complete` requires a complete underlying page with no envelope omission; nonempty output
uses `read_selected_evidence`, while empty output uses `refine_question_in_selected_source`.
`more_available` requires positive progress and `run_scoped_search_for_all_matches`. Ask
exposes no cursor. Excerpt limits are 2,048/16,384 bytes per-item/combined; the full canonical
envelope, including every metadata field, is <=32,768. Shrinking cannot hide a bad citation or
produce empty success from nonempty Search. Error packets retain scoped Search's safe
`problem`, `cause`, `active_publication_impact` and `next_step` under the new schema.

The exact CLI schema is frozen separately in
[`cli-response-schema.json`](../../tests/fixtures/source-ask-v1/cli-response-schema.json).
See [CLI Reference](./cli.md), [ordinary CLI/SDK workflow](../how-to/ask-within-one-source.md)
and [ADR-0017](../decisions/0017-single-source-evidence-only-cli-ask.md).

## MCP

Status: implemented for the exact current fifteen-tool inventory. The canonical detailed contract is
the [MCP Contract Reference](./mcp-contract.md); this summary must remain aligned with that page
and the live server inventory.

MKE exposes exactly fifteen tools:

- `list_libraries`
- `ingest_file`
- `get_run`
- `search_library`
- `ask_library`
- `list_libraries_v1`
- `search_library_v1`
- `ask_library_v1`
- `search_library_v2`
- `read_evidence_v1`
- `list_sources_v1`
- `browse_source_evidence_v1`
- `list_sources_v2`
- `browse_source_evidence_v2`
- `search_source_evidence_v1`

Single-Source Search uses an explicit current Source/Publication selection and cursor-only
continuation, with `mke.search_source_evidence_response.v1` and full Source/Publication/revision/
Run/content scope identity. It constrains candidates before strategy budgets and completes the
eligible set without Library fallback. See the
[canonical scoped contract](./mcp-contract.md#search-within-one-selected-source) and
[CLI/MCP workflow](../how-to/search-within-one-source.md). Old unscoped Search/Ask contracts remain
unchanged. Scoped CLI Ask composes this existing tool; it adds no MCP Ask tool or parameter.
The [ordinary SDK consumer](../how-to/ask-within-one-source.md#run-the-ordinary-sdk-consumer)
uses discovery, scoped Search and exact read and rejects inconsistent authority/citations.

`ask_library` returns deterministic Evidence packets, not model-generated answers. Successful
responses include:

```text
ok
ask_id
question
answer_status
summary
evidence
limitations
```

`answer_status` supports `evidence_found` and `insufficient_evidence` in C2. No-match Ask is not
an error: it returns `ok=true`, `answer_status="insufficient_evidence"`, an empty `evidence` list,
and a limitation explaining that no active Evidence matched the search terms.

The MCP server runs over stdio through `mke mcp --allowed-root <path>`. It uses the same typed
runtime composition root as CLI ingest, Run inspection, Search, and Ask. The owner startup command
may select `--retrieval-strategy cjk-active-scan-overlap-v1`, the opt-in
`mixed-cjk-fts-intent-v1` candidate, or an explicit rollback; MCP requests
cannot select or override retrieval strategy. `ingest_file`
has the stable contract `ingest_file(config, path)`, only accepts files under the configured
allowed root, and currently supports `.pdf`, `.mp4`, `.mp3`, `.wav`, and `.m4a`. MCP requests
cannot include transcription
command argv or override retrieval policy, provider, model, cache, endpoint, credential, or
download policy.
MCP rejects PDF inputs larger than 100 MB with `problem="input_file_too_large"` before opening the
PDF extractor. PDF `ingest_file` success and `get_run` responses include `intake_report` when a
Run has one.
Normal PDF ingest validates and persists a successful `PdfIntakeReport` in the same SQLite
transaction as Publication activation; a report insertion failure returns the stable
`pdf_ingest_failed` error with unchanged active-Publication impact and no raw storage details.
When faster-whisper is selected, startup performs cache-only readiness checks before stdio begins.
Cancellation and shutdown terminate registered adapter children and wait for Run cleanup.
`search_library` and `ask_library` read active Publication Evidence only and share the same
Evidence locator payload shape.

HTTP, CLI, MCP, and the workspace must use the same application services and project-owned DTOs.

Catalog/browse add `mke.list_sources_response.v1` and `mke.browse_source_evidence_response.v1`.
Native `request` envelopes have disjoint initial/cursor-only branches; page size is 1–20/default10.
Page ranges are inclusive and timestamp ranges select overlap with an exclusive end. The active
SQLite snapshot pins metadata, coverage and Evidence. Producing-Run coverage discloses omitted
count arrays and `not_observed` reports; prefixes remain untrusted previews and exact text is read
through unchanged `read_evidence_v1`. These current-checkout additions are not included in the
historical ten-tool release receipt. See [Discover And Read Sources](../how-to/discover-and-read-sources.md).

## Compiled Library Export V1

`mke library export` has a closed `mke.compiled_library_export_response.v1` interface. Success has
exactly `schema_version`, `ok`, `library_id`, `source_count`, `evidence_count`, and
`manifest_sha256`. Failure has exactly `schema_version`, `ok`, `problem`, `cause`,
`active_publication_impact`, and `next_step`; the impact is always `unchanged`.

A committed export contains exactly these paths:

```text
export-manifest.json
sources/<content-sha256>.md
evidence/<content-sha256>.jsonl
```

`export-manifest.json` is canonical UTF-8 JSON using schema
`mke.compiled_library_export.v1`. Its closed top level contains `schema_version`,
`evidence_schema="mke.evidence_ref.v1"`, `markdown_format="mke.compiled_markdown.v1"`, the exact
`mke.active_publication_observation.v1` `observation`, and sorted `sources`. Each source entry binds
the Source, active Publication revision, published Run, RunManifest extractor/stages, content
fingerprint, media type, display name, Evidence count, relative content paths, and exact SHA-256
digests. The manifest has no time or random export identity.

Each non-empty Evidence JSONL line is canonical JSON conforming exactly to
`mke.evidence_ref.v1`. It carries Evidence, Source, Publication, and Run IDs; content fingerprint;
Publication revision; exact text; and a page or timestamp locator. Records are sorted by locator
and Evidence ID. JSONL EvidenceRef records remain the machine authority.

Each Source Markdown file conforms to `mke.compiled_markdown.v1`, with fixed front-matter order,
renderer-owned locator headings and anchors, and exact Evidence text. Markdown is a readable
derivative. Consumers must not infer authoritative identity from Markdown or allow untrusted
display names and Evidence text to create metadata.

All JSON and JSONL objects are closed. Readers must reject unknown schema versions, unknown fields,
inventory drift, digest drift, path traversal, link/device entries, count drift, ownership drift,
or a missing/invalid final manifest.

## Bounded Direct Audio

The v0.1.4 bounded direct-audio contract adds `audio/mpeg`, `audio/wav`, and `audio/mp4` Source rows through the
canonical dispatcher. The profile is MP3, WAV/PCM, or M4A/AAC up to 15 minutes and 100 MiB. Its
extractor fingerprint is `faster-whisper-audio-v1:<64 lowercase hex>`, required stages are the
closed audio transcription stages, and Evidence locators use `timestamp_ms`. Evidence remains
`mke.evidence_ref.v1` with existing Source, Run, Publication, revision, fingerprint, and text
fields; no audio metadata fields are added.

Direct audio requires a cache-only faster-whisper owner on Darwin arm64 plus one explicit positive
`direct_audio_footprint_bytes` / `baseline_plus` pair. It has no default, recommendation, or SLA.
Missing authority stops before Source and Run before model work. The immutable snapshot is
validated before an atomic active Publication switch.

## Compiled Library Export V2

V2 reuses the exact v1 structure and fields. Only these descriptors change:

- `mke.compiled_library_export.v1` to `mke.compiled_library_export.v2`;
- `mke.compiled_markdown.v1` to `mke.compiled_markdown.v2`; and
- `mke.compiled_library_export_response.v1` to `mke.compiled_library_export_response.v2`.

The live domain validator accepts this exact authority matrix:

| Media type | Locator | Required stages | Extractor fingerprint |
|---|---|---|---|
| `application/pdf` | `page` | `candidate_evidence + pdf_text_extraction` | `builtin-pdf-text-v1 or pymupdf-text-v1` |
| `application/pdf` | `page` | `candidate_evidence + pdf_ocr_extraction` | `pdf-ocr-eval-v1:<64 lowercase hex>` |
| `video/mp4` | `timestamp_ms` | `candidate_evidence + video_transcription` | `builtin-video-transcript-v1, local-command-video-transcript-v1, or faster-whisper-v1:<64 lowercase hex>` |
| `audio/mpeg, audio/wav, audio/mp4` | `timestamp_ms` | `audio_transcription + candidate_evidence` | `faster-whisper-audio-v1:<64 lowercase hex>` |

The PDF OCR row is comparison-only PDF OCR, not production OCR. Required stages are exact sets;
their rendered order above matches the canonical sorted DTO form.

Evidence stays `mke.evidence_ref.v1`. V2 adds no Source, manifest-entry, Evidence, Markdown
frontmatter, response, codec, channel, sample-rate, duration, provider, model, or report field.
The success fields are exactly `schema_version`, `ok`, `library_id`, `source_count`,
`evidence_count`, and `manifest_sha256`. Error fields are exactly `schema_version`, `ok`,
`problem`, `cause`, `active_publication_impact`, and `next_step`; they are identical to v1.
Default v1 and explicit v1 remain byte-identical for the same snapshot; the v1 and v2 consumers do
not cross-consume. Opaque Source, Run, Publication, and Evidence IDs retain run-local random
semantics; determinism is for repeated export of one snapshot, not fresh re-ingest across stores.

## PDF Observation And Compiled Library Export V3

Opt-in Source v2 adds `pdf_extraction_observation` using the closed
`mke.pdf_extraction_observation.v1` schema; non-PDF Sources carry null. All keys, strict scalar
types, unknown semantics, page partition and returned/omitted bounds are documented in the
[MCP Contract Reference](./mcp-contract.md#opt-in-pdf-extraction-observation) and frozen in the historical
`tests/fixtures/pdf-extraction-observation-v1/mcp-tool-schemas.json` fixture. The complete current
inventory is `tests/fixtures/source-search-v1/mcp-tool-schemas.json`. Old v1 Source request/response
schemas and Evidence descriptors remain unchanged; versioned cursors cannot cross operations.

Explicit Export v3 retains the exact v2 top-level manifest keys, Source/Evidence identity and
authority/media/stage matrix. Its format names are `mke.compiled_library_export.v3`,
`mke.compiled_markdown.v3` and `mke.compiled_library_export_response.v3`. Each Source descriptor
adds exactly one required `pdf_extraction_observation` key. PDF objects use the same schema as
Source v2; other media use null. PDF details contain at most the first 256 pages, with explicit
returned/omitted ranges and whole-document counts. No new sidecar or inventory entry is added.

V3 Markdown adds a canonical JSON observation section before Evidence; it remains derivative.
Evidence JSONL stays exact `mke.evidence_ref.v1` with the same bytes as v2 for one snapshot.
Response success/error key sets and safety limits are unchanged, with explicit `.v3` schema
versions. The standalone stdlib validator emits `mke.compiled_library_export_consumer.v3` and
rejects invalid fields/types/counts/ranges, mismatched page character counts, inventory, hashes
or lineage. V1/v2 consumers remain strict and do not accept v3. Default export remains v1.

Missing observations are nullable `not_observed`, with empty arrays and no inferred zeros.
Decorative raster images count as present; vectors and image meaning remain unobserved. Old
read-only databases are not migrated or backfilled. See the
[native proof](../how-to/observe-pdf-extraction-scope.md) and
[ADR-0015](../decisions/0015-pdf-extraction-observations.md).

## Quotation comparison

`from mke.revisit import compare` is the public checkout import. The caller separately
authorizes the original and supplies only verified, currently permitted active Evidence.
Use one row per Evidence, with a native browse entry's `evidence` descriptor and its
complete exact-read `text`. Match all descriptor fields, authority and chunks upstream.
Never pass an unfiltered Library and filter the results afterward.

```python
from mke.revisit import compare

original = {"evidence": old_descriptor, "text": old_text}
notice = {"evidence": notice_descriptor, "text": notice_text}
sentence = "灯架、灯具入库扫码后，可自动恢复可租状态。"
start = old_text.index(sentence)
result = compare(original=original, active=[original, notice], query="扫码",
                 start=start, end=start + len(sentence), limit=2)
for candidate in result["candidates"]:
    print("Match", candidate["overlap"], candidate["evidence"]["locator"])
    quote = candidate["quotation"]
    if quote is not None:
        print("Suggested quotation", quote["text"])
```

Only include the original in `active` if it belongs to the current permitted sequence.
The import opens no store or file. It verifies UTF-8 length and SHA-256, descriptor structure,
selection bounds and per-Source edition consistency. It cannot independently grant access,
check active status, authenticate the supplier or verify a physical original. Supply a list
or tuple. Missing scope is an error. Empty scope yields zero candidates. Invalid inputs,
duplicate Evidence IDs, excess budgets and stale continuation raise `ValueError`.
Omitting required keywords raises `TypeError`.

The JSON-ready `mke.revisit.v1` result has `original` (descriptor, original query, quoted text,
zero-based half-open Unicode code point offsets, text verification and state), `scope`,
`candidates`, `returned`, `available`, `next_offset` and `limitations`.
`historical_only` means the anchor is outside the supplied active sequence.
The additive `selection_context` field describes the original in context. Its `start`, `end`
and `text` bound the enclosing sentence span. If it exceeds 512 code points, keep at most
96 extra code points on each side. `omitted_before` and `omitted_after` indicate a partial
selection within that span. `clipped_before`, `clipped_after` and `clipped` describe any
additional truncation of the context window. Only `original.text` is the selected quotation.
The context has no effect on matching, identity or rank.

The scope snapshot covers the quotation, query, offsets and permitted descriptors, including
text digests. Counts describe supplied Sources, records and UTF-8 bytes. Limits are 2,000
records, 8 MiB in total, 256 KiB per text, 1–512 selected characters and a 1–128 character query.
A page contains 1–10 results when available, default six. To continue, repeat the request
with `offset=result["next_offset"]` and `snapshot=result["scope"]["snapshot"]` until null.
Restart on change. This continuation carries no authorization.

Use `candidate["quotation"]` for a suggested citation. It contains `text`, `start` and `end`
within the exact candidate Evidence. A common substring can omit a negation. For example,
“可直接入场。” can occur in “雨天的南门不可直接入场。” Never copy `overlap` or `excerpt` as
the suggested citation. They are match diagnostics. Automatic selection expands through the
sentence terminator and closing quotes, preserves a single line wrap and stops at a paragraph
break. If this exceeds 512 code points, `quotation` is null. Read the full Evidence and
explicitly select an appropriate range. A selected span may still need surrounding context.
An explicit selection always keeps its exact offsets on reopening.

Every candidate carries its exact descriptor, overlap, first match start, excerpt and
`query_hit`. The longest exact slice with at least three letters or digits wins, earliest in the
candidate on ties. Failing that, the literal query is eligible. The `basis` field distinguishes
`selection` from `query`. Sort by descending case-folded alphanumeric length, descending exact
length, ascending content fingerprint, locator start and Evidence ID. Show the first occurrence
of each case-folded alphanumeric wording before repeats. The heuristic can miss paraphrases
or favor boilerplate. It makes no claim about graphic content, unexamined material or validity.

See the [executable example](../how-to/revisit-evidence.md), [CLI](cli.md#revisit),
[closed JSON schemas](../../tests/fixtures/revisit-v1/cli-response-schema.json) and
[ADR-0018](../decisions/0018-evidence-revisit.md).

## Whole-note consumers

The [local note CLI](cli.md#whole-note) reads several references in one explicitly
authorized Library snapshot. It preserves order and partial results and reuses the
comparison above. No change to the Python import, native tools, or single-citation
response is required. A host opting in must support the new envelope and exit 3,
retain the indicated gaps and review the selected outgoing quotations. Use the
existing Python operation on separately authorized records for narrower grants.
