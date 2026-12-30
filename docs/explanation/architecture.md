# Architecture

## Deterministic Retrieval Order

FTS orders in SQL by
`score, locator_start, locator_kind, locator_end, source_sha256`.
CJK active scan orders in Python by
`-overlap_count, -overlap_ratio, content_fingerprint, locator_kind, locator_start, locator_end`.
The CJK key is not SQL-derived. `source_sha256` binds immutable Source bytes on the FTS path;
`content_fingerprint` binds immutable Source bytes on the CJK active-scan path.

Opaque identifiers remain identity fields, not ordering authority.
Publication revision and Evidence text identity are not current tie-break fields.
The owner-selected FTS and CJK strategies have strategy-specific tie semantics.
This contract does not promise one cross-strategy display order.

The deterministic retrieval order contract uses retrieval strategy revision 2. It keeps active
Publication authority unchanged, invalidates older cursors rather than mixing revisions, and
separates historical byte validation, current replay, tie-only differential evidence, and one-shot
canonical publication. See
[ADR-0012](../decisions/0012-deterministic-retrieval-order.md) and the
[proof workflow](../how-to/run-deterministic-retrieval-order-proof.md).

## Product Boundary

Multimodal Knowledge Engine converts documents and media into published Evidence that users and Agents can search, cite, and ask questions over.

## Domain Vocabulary

`Library`, `Source`, `Asset`, `Run`, `Artifact`, `Segment`, `Passage`, `Evidence`, and `Publication` are the public product concepts.

## Lifecycle

```text
Source
  -> immutable Asset
  -> observable Run
  -> candidate Evidence and RunManifest
  -> validated Run
  -> active Search projection
  -> atomic Publication switch
  -> Search / Ask Evidence
```

A failed, interrupted, superseded, or partial Run never changes the active Publication. Retry
creates a new immutable Run.

Run state changes use transaction-local compare-and-set updates. Each successful state update and
its matching append-only Run event commit in the same SQLite transaction. Candidate Evidence,
Manifests, active FTS replacement, Publication rows, Source pointers, intake reports, and events
therefore roll back together when the final transition loses a race.

The current PDF and short-video slices implement only the lifecycle concepts needed to prove
trustworthy Search:
`Library`, `Source`, `Asset`, `Run`, `Evidence`, `RunManifest`, and `Publication`. `Artifact`,
`Segment`, and `Passage` remain public vocabulary for later cross-modal and Ask workflows, but
their durable semantics are not stabilized before the PDF and video slices validate the lifecycle.

## Publication Semantics

Publication is atomic per `Source`.

```text
candidate Evidence + RunManifest
  -> validate counts, locators, extractor fingerprint, required stages
  -> check Run generation and Source active revision
  -> create Publication
  -> replace this Source's active FTS5 rows
  -> switch Source.active_publication_id
  -> persist a successful PDF or transcript intake report when required
  -> mark Run published
```

Candidate, failed, superseded, or historical output is not stored in the active FTS5 projection.
Search reads only active Publication rows and joins back through the active Publication identity.
A stale Run that loses the Source generation or active revision check is marked `superseded`
without changing active Search visibility.

The normal PDF application path supplies its successful `PdfIntakeReport` to activation. SQLite
validates the report against the candidate page Evidence and inserts it through the same
activation transaction. A prepared candidate or manual activation may retain the existing
optional-report behavior, while failed extraction reports remain on the separate report path.

For recognized `faster-whisper-v1:<64 lowercase hex>` Manifests, activation additionally requires
a validated `TranscriptIntakeReport`. The Publication row, active FTS5 replacement, Source pointer,
required successful PDF or transcript report, `published` Run state, and publication event commit
in one SQLite transaction.
Any failure rolls all of them back. Failed and superseded Runs therefore cannot expose a successful
report, and legacy PDF or sidecar video Publications remain valid without one.

## Transcript Protocol

The provider-neutral transcript boundary uses project-owned `VideoMediaInfo`,
`VideoTranscriptSegment`, optional `TranscriptionProvenance`, `ParsedVideoTranscript`, and
`TranscriptExtractionResult` DTOs. Existing `mke.video_transcript.v1` sidecars may omit the
additive `transcription` object. First-party faster-whisper output must provide complete validated
provenance before a later runtime adapter can construct a successful `TranscriptIntakeReport`.

The shared parser enforces a 15-minute media-duration limit, a 10,000-segment limit, positive
integer millisecond media duration, stable timestamp ranges within that duration, bounded identity
strings, and exact provider/model revision rules. Application preflight rejects missing, empty,
non-MP4, or over-100-MiB inputs before hashing, provider execution, or Run creation.

Direct audio uses the additive `mke.audio_transcript.v1` protocol and the
`faster-whisper-audio-v1:<64 lowercase hex>` extractor authority; it does not reinterpret
`mke.video_transcript.v1`. MP3, WAV/PCM, and M4A/AAC inputs are bounded to 15 minutes and 100 MiB.
The canonical dispatcher creates an immutable snapshot and routes Python, CLI, and stdio MCP into
the same lifecycle. A complete Run switches the active Publication atomically; failure or partial
output leaves the previous active Publication unchanged.

Direct audio is composed only for a cache-only faster-whisper owner on Darwin arm64 with an
explicit positive `direct_audio_footprint_bytes` and `baseline_plus` mode. The pair has no default,
recommendation, or SLA. Missing policy and unsupported platforms stop before Source and Run before
model work while the PDF and video owners remain usable.

## Current Runtime Shape

The runtime is an in-process CLI plus a project-owned application service. SQLite remains the
domain truth and owns the rebuildable active FTS5 projection. The built-in PDF adapter extracts
page-addressed text Evidence from deterministic text-layer PDFs. Video transcription now sits
behind a project-owned `TranscriptProvider` port: the default `SidecarTranscriptProvider` reads
timestamp-addressed transcript Evidence from a deterministic local sidecar for the documented
short MP4 fixture profile, while `LocalCommandTranscriptProvider` also binds the package-owned
faster-whisper subprocess. `src/mke/runtime.py` is the shared CLI/MCP composition root. Preparation
is explicit; doctor, ingest, MCP startup, and adapter execution are cache-only. Requests cannot
supply command argv or download policy. Deterministic proof remains sidecar-backed and model-free.
CLI faster-whisper ingest performs readiness before engine construction, while successful
provenance uses the runtime profile resolved by CTranslate2. Adapter failure metadata remains typed
through the provider and application layers so interfaces can return the correct operator action.
Cancellation remains latched for each cancelled MCP operation, closing the interval between worker
start and child-process registration without cancelling sibling work.

## Owner Lifecycle And Concurrency

`SQLiteStore` connection construction performs no unfinished-Run recovery. Direct
`KnowledgeEngine` construction is one owner boundary and performs recovery for that engine.
Repeated request engines built from one shared `RuntimeConfig` use `owner_state` to recover each
database once for that owner. Search, Ask, and Run inspection can therefore construct short-lived
engines without interrupting Runs created after owner startup.

Each cancellable request begins one opaque process operation ID. Adapter children register under
that ID, request cancellation targets only that operation, and late registration observes the same
cancel latch. Only owner `shutdown()` broadcasts termination across scoped and unscoped children.

The owner also contains a condition-based bounded admission primitive with one active slot and one
bounded waiter by default. It exposes only capacity, active count, waiting count, and
`available`/`busy`/`overloaded` state. Current PDF and video ingest paths do not acquire an
admission lease, so this primitive changes neither their throughput nor any public request or
response contract.

The real transcription proof builds a temporary SQLite workspace and invokes the same application
composition without calling model preparation. The deployment proof builds the project wheel,
installs `wheel[transcription]` under lock-derived constraints in an external temporary
environment, then compares installed CLI results with a real stdio MCP Python SDK client. Both
paths require an already prepared exact model revision and remain cache-only.

The retrieval evaluator is a separate offline diagnostics surface. It validates a strict external
manifest, snapshots exact fixture bytes, ingests through the same application service into two
fresh temporary SQLite workspaces, and compares stable page/timestamp locator outcomes from the
existing Search and evidence-only Ask contracts. It does not duplicate retrieval SQL, change
Publication behavior, or impose a quality threshold.

The E2 numeric comparator added a project-owned query-policy compiler at the SQLite composition
boundary. After the frozen candidate passed all 14 gates, ADR-0007 promoted
`numeric-grouping-v1` as the runtime default for that stage. It preserves the compact numeric token and
adds one right-grouped adjacent-token phrase inside the same FTS5 `MATCH` statement. Owner
configuration may select allowlisted `current` rollback through typed `RuntimeConfig` and the
global CLI/MCP startup option. The selector is fixed before engine construction and is not exposed
through Search, Ask, or MCP request DTOs.

Policy selection changes query compilation only. It does not change indexed text, tokenizer
configuration, ranking SQL, Publication semantics, result DTOs, Search limits, database schema, or
index contents, so rollback requires no migration or rebuild. Development, public holdout, and E1
observations are compared through the existing evaluation runner from one protocol-bound immutable
snapshot. The comparator traces the actual FTS5 statements executed by Search and checks the
observed SQLite schema and local provider identities before passing its scope gates. The result is
bound into a source-content-addressed artifact whose nested observations and metrics are
independently validated.

E3-A is another offline diagnostics surface, not a runtime retrieval layer. It ingests the
development corpus into two temporary SQLite workspaces and the public holdout corpus into two
separate workspaces. Active Evidence is enumerated from SQLite domain truth; the FTS5 projection
is independently checked for exact Evidence IDs, locator labels, and text hashes. Search, Ask
Search, and full-result rank probes remain separate observations. The probe established that the
current `rank` pseudo-column equals SQLite FTS5 default `bm25()` ordering and scores for this
protocol, so documentation may name the observed profile `sqlite_fts5_default_bm25`.

The FTS5 query compiler remains ASCII-oriented. E3-A records graded metrics and deterministic miss
symptoms without claiming a general CJK tokenizer or broad CJK retrieval support.

E3-B adds an offline comparison candidate, not a runtime retrieval layer. The
`cjk-trigram-overlap-v1` runner first observes the unchanged `numeric-grouping-v1` path. Only when
that compiler returns an empty query does it build an evaluation-only SQLite FTS5 `trigram`
projection from the immutable active Evidence snapshot and apply a deterministic overlap scorer
over frozen page text. The normal `active_evidence_fts` projection, Publication activation,
Search/Ask DTOs, owner runtime selector, CLI/MCP runtime behavior, HTTP, UI, embeddings, vector
search, hybrid retrieval, RRF, reranker, and query rewrite remain unchanged.

E3-F adds a runtime strategy boundary without adding persistent state:

```text
owner-startup retrieval strategy
  -> compile once with numeric-grouping-v1
     -> compiled non-empty -> active_evidence_fts -> active Publication Evidence
     -> compiled-empty + eligible CJK -> bounded active Evidence scan -> overlap rank
     -> compiled-empty + ineligible -> stable validation result
```

`cjk-active-scan-overlap-v1` reads text only through active Publication joins in SQLite domain
truth. It does not create projection rows, metadata, caches, vectors, or schema changes. Mixed
ASCII+CJK and numeric compiled non-empty queries are FTS-only even after an FTS zero-hit, so the
runtime never silently discards ASCII or numeric constraints. Search and Ask share this routing;
MCP tools cannot override it per request.

The strategy still requires the existing `active_evidence_fts` base projection for compiled
non-empty queries. Doctor checks that the FTS5 table exists and exactly matches active Publication
Evidence. "No projection" in the active-scan contract means no additional CJK projection.

After the E3-F launch gate, `cjk-active-scan-overlap-v1` is the default when the owner omits the
selector. The owner can still select an allowlisted strategy before `KnowledgeEngine`
construction. Doctor checks are read-only. Active-scan rebuild is a stable no-op only for the
additional CJK projection; base FTS rebuild is not implemented. Rollback to `numeric-grouping-v1`
or `current` requires no migration. E3-C through E3-E remain future, evidence-gated stages. The E3-F strategy
does not add embedding, vector search, hybrid retrieval, RRF, reranking, query rewrite,
Passage/chunk, OCR, HTTP, or UI behavior.

The opt-in `mixed-cjk-fts-intent-v1` candidate preserves that default and the existing numeric
compiler. For a compiled-nonempty query with CJK, the complete active FTS match set remains the
ASCII/numeric admission gate. Within a bounded consistent read, NFKC/casefold/whitespace-normalized
CJK trigrams filter and rank candidates before limits or MCP page slices. Matching and excerpts
map back to unchanged original Evidence and stable FTS tie order. This introduces no second
projection, schema migration, request-time strategy override, or new Publication authority.

E3-C PR 1 adds a comparison-only local embedding prerequisite without adding runtime dense
retrieval. Provider-neutral DTOs live under `mke.embeddings` and `mke.vector`; SentenceTransformers,
Hugging Face Hub, torch, NumPy adapter details, and `sqlite-vec` stay behind adapter boundaries.
The `qwen3-embedding-0.6b-exact-v1` compatibility proof validates the exact
`Qwen/Qwen3-Embedding-0.6B` revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, cache-only CPU
float32 loading, zero truncation for the frozen 70-page corpus, deterministic vectors, exact-cosine
ordering, and the amended resource ceilings. This proof does not change normal Search, Ask, MCP,
or the runtime default and does not approve a future API adapter, fusion, reranking, or promotion.

E3-C PR 2 adds a dense comparison evidence path, still off-default. It runs a two-phase protocol:
development first records `selected_threshold=0.58` in a committed development freeze, then exactly
one public holdout observation creates a holdout receipt and comparison artifact. The artifact
compares four arms: E3-A historical FTS5, `cjk-trigram-overlap-v1`,
`cjk-active-scan-overlap-v1`, and `qwen3-embedding-0.6b-exact-v1`. The result is
`candidate_status=completed`, `e3d_status=eligible`, and
`runtime_promotion_status=not_evaluated`. Eligibility means a future E3-D hybrid/RRF experiment
may be planned; it is not runtime promotion and does not change Search, Ask, MCP, owner startup,
SQLite domain truth, API adapters, RRF, reranking, query rewrite, HTTP, or UI.

E3-D adds a comparison-only RRF fusion artifact over the current
`cjk-active-scan-overlap-v1` runtime observations and the E3-C
`qwen3-embedding-0.6b-exact-v1` dense observations. It uses rank-only fusion and does not combine raw lexical and dense scores.
Development recorded `development_status=valid_negative` because
the fused unanswerable no-hit gate regressed, so holdout was not observed. This evidence does not
change Search, Ask, MCP, owner startup, SQLite domain truth, Publication, ingestion, or runtime
default behavior.

E3-E adds a comparison-only deterministic relevance gate and reranker artifact over the E3-D
lexical+dense union. It selects `strict-constraint` on development, records
`development_status=passed`, then observes holdout once after the exclusive development freeze.
Holdout records `holdout_gate_status=failed` and `runtime_promotion_status=not_evaluated` because
hard-negative failure remains above the current runtime comparator. E3-E is not a runtime strategy:
it does not read qrels, grades, query category labels, split labels, or expected locators as
candidate scoring input, and it does not change Search, Ask, MCP, owner startup, SQLite domain
truth, Publication, ingestion, runtime defaults, API reranker, LLM judge, local cross-encoder,
query rewrite, HyDE, segmentation, HTTP, or UI. No API reranker, LLM judge, local cross-encoder,
query rewrite, HyDE, or segmentation is approved by this artifact.

CLI and MCP errors share one project-owned `PublicError` serializer. Only allowlisted stable causes
can reach public output; unknown exception text is replaced with
`operation failed; details were redacted`. Public payloads contain `problem`, `cause`,
`active_publication_impact`, `next_step`, and an optional `run_id`, never local paths, argv, stderr,
cache locations, endpoints, secrets, or tracebacks.

## Versioned Evidence Provenance Snapshot

The additive v1 MCP read tools observe active Publications and return strict Evidence provenance.
They call unchanged retrieval, then bulk-enrich returned Evidence IDs from SQLite before the same
PEP 249 transaction closes. The graph gate compares Source active pointers and revisions,
Publication and published Run ownership, RunManifest counts and asset SHA-256, and active Evidence
ownership. Any missing or mismatched edge fails closed. `SearchResult`, CLI presentation, ranking,
evaluation, and the five legacy MCP contracts remain unchanged.

## Current Module Shape

```text
src/mke/
  runtime.py
  domain/
  application/
  adapters/
    embedding/
      sentence_transformers.py
    pdf/
    sqlite/
    vector/
      exact_cosine.py
      sqlite_vec.py
    video/
      faster_whisper.py
      faster_whisper_cli.py
      process.py
  embeddings/
    contracts.py
    readiness.py
  interfaces/
  proof/
    local_knowledge.py
    transcription.py
    mcp_deployment_client.py
  evaluation/
    manifest.py
    metrics.py
    numeric_artifact.py
    numeric_comparison.py
    chinese_artifact.py
    chinese_diagnostics.py
    chinese_protocol.py
    chinese_report.py
    chinese_runner.py
    dense_compatibility.py
    graded_metrics.py
    report.py
    runner.py
  retrieval/
    query_policy.py
  vector/
    contracts.py
```

The domain and application layers must not depend on FastAPI, database implementations, model SDKs, LangChain, or LlamaIndex.

## Read-only Compiled Library Export

The read-only compiled Library export is a command-specific composition over the same domain
authority. It opens the existing SQLite database without migration or unfinished-Run recovery and
captures the complete active Publication graph in one SQLite transaction. Count and aggregate
UTF-8 budgets are checked before all Evidence text is materialized. The immutable snapshot then
flows through project-owned DTOs to a filesystem publisher; the renderer never receives a SQLite
connection, cursor, row, or database path.

The publisher creates one new child output directory and writes one Source at a time. Content
files are written, closed, re-read, and digest-checked before it publishes the manifest as the
final commit marker. A directory without a valid `export-manifest.json` is incomplete. Catchable
failures clean up only entries whose call-owned identity can be proven, and no export path mutates
SQLite or active Publication state.

The snapshot does not read original Source files. SQLite owns active Publication facts;
`mke.evidence_ref.v1` JSONL owns portable provenance. Markdown remains derivative, and EvidenceRef
JSONL remains authoritative for Source, Run, Publication, revision, fingerprint, locator, and
Evidence text. A downstream compiler cannot replace that authority.
# MCP completeness continuation

The completeness-aware MCP path remains a thin local stdio adapter over the shared application and
SQLite authority:

```text
MCP stdio request
  -> strict request-envelope validation
  -> shared owner runtime
  -> active-Publication application/repository transaction
  -> strategy selection or exact active Evidence range
  -> deterministic UTF-8 and response budgeting
  -> strict structured MCP result
```

`active_set_fingerprint` is derived inside the same validated read transaction and exists only as
a continuation-invalidation observation. It is not stored, activated, or treated as a
Publication. MCP adds no parallel SQLite authority, ranking path, Agent loop, or network service.

## Active Source Read Snapshots

The current Source catalog/browse additions validate Library ownership and the active
Source/Asset/Publication/Run/Manifest/Evidence graph, authenticate continuations, and load selected
metadata, producing-Run coverage and Evidence within one SQLite read transaction. They reuse the
existing transaction rather than issue nested BEGIN or create a competing catalog index. A
concurrent Publication replacement cannot mix the old Source metadata with the new report/text;
a later continuation expires against changed authority. Catalog reads no Evidence text.

Coverage is bounded persisted observation with explicit array omission or `not_observed`, not an
OCR/transcript/scene capability score. Exact stored text is recovered through the existing read
contract and independently checked against the complete citation descriptor. ADR-0014 does not change
Source/Publication activation or Search ranking. Its later versioned observation extension is
described below. See
[ADR-0014](../decisions/0014-source-discovery-and-browsing.md) and the
[public walkthrough](../how-to/discover-and-read-sources.md).

## Producing-Run PDF Observations

The PyMuPDF text adapter records displayed-raster presence alongside unchanged normalized text
counts. A new additive table binds this observation to the producing Run; it shares the report
write/activation transaction and cannot overwrite a conflicting same-Run observation. Required
PDF text/OCR stages, Evidence bytes and locators, Search/Ask and atomic Publication authority
remain unchanged. Decorative raster images are observed; vectors and image meaning are not.

Source v2 reads aggregates and at most 256 page details in its same validated snapshot, with exact
returned/omitted ranges. Missing older rows/tables are nullable `not_observed`, including read-only
export without migration. Explicit Export v3 adds the same object to Source descriptors/Markdown;
old Source v1 and Export v1/v2/defaults remain closed and unchanged. The independent validator
checks exact portable Evidence, and the Viewer consumes validated v2/v3 snapshots. V2 inputs show
unknown scope. No original Source file is reopened to infer missing history. See
[ADR-0015](../decisions/0015-pdf-extraction-observations.md).

## Scoped Evidence-Only CLI Ask

The opt-in CLI Source/Publication pair composes one validated scoped Search snapshot, retaining
scope admission before retrieval limits/budgets/ranking. Project-owned CLI DTOs validate all
citations before reducing the page to fit the complete canonical envelope. Selection truth
records both underlying continuation and envelope omission. No Search cursor is exported as an
Ask continuation, and no application/domain/storage Ask authority changes.

The ordinary SDK consumer uses the existing Source catalog, scoped Search and exact-read ports
under one stdio owner. Each call uses its existing read transaction; the client compares full
lineage and authority snapshots, streams text/digest checks, and verifies excerpt byte windows
before emitting one bounded receipt. Publication or descriptor changes fail closed.
`evidence_found` is stored lexical matching, not semantic answer verification. See
[ADR-0017](../decisions/0017-single-source-evidence-only-cli-ask.md) and the
[CLI/SDK walkthrough](../how-to/ask-within-one-source.md).

## Quotation reader

[ADR-0018](../decisions/0018-evidence-revisit.md) adds a read-only local session. The
operator chooses the Source scope and original directory. Each request takes a bounded
SQLite snapshot without invoking migration, Run recovery or a second writer. A historical
quotation can be resolved by exact bound identity while candidates come from the scoped
active view. Only verified source bytes can produce a page image. The temporary loopback
UI has no general file, ingest or hosted service endpoint. The application and CLI reuse
the [pure scoped comparison](../reference/contracts.md#quotation-comparison).
