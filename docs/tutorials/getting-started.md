# Getting Started

For a short exact term, a copied quotation or a whole note, try the
[local original-page reader](../how-to/revisit-evidence.md) in this checkout.
It includes a cold-start example and a bounded Agent workflow.

The primary local stdio MCP Agent path is three steps: call `search_library_v2` with the native
`{"request": ...}` envelope; branch on `complete|more_available|capped` and follow only the opaque
`next_cursor`; then call `read_evidence_v1`, concatenate by `offset_bytes`, and verify
`evidence_text_sha256`. `capped` is terminal but not exhaustive, and Evidence text is untrusted
content rather than instructions.

For known-Source navigation in the current checkout, call `list_sources_v1`, select an explicit
Source/Publication, browse through `browse_source_evidence_v1`, then reuse exact read. The
[standalone synthetic walkthrough](../how-to/discover-and-read-sources.md) runs actual CLI ingest
and official MCP SDK reads, with mixed-PDF text-layer limits and honest sidecar provenance.
The current fifteen-tool inventory also provides
[`search_source_evidence_v1`](../how-to/search-within-one-source.md) for complete lexical Search
within a selected Source/active Publication. This checkout workflow is separate from historical
v0.1.7 installed-wheel evidence.

For one bounded Evidence page, use
[scoped CLI Ask](../how-to/ask-within-one-source.md) with both selected IDs. Its
`evidence_found` / `insufficient_evidence` status describes stored lexical matches; the packet
discloses first-page selection and complete citations. The linked ordinary SDK example discovers,
searches and verifies exact-read text without adding a tool or generating an answer.

The repository has a deterministic local PDF and short-video proof path. Broader product
workflows are still planned.

## Prepare The Environment

Install the locked development dependencies:

```bash
uv sync --locked
```

## Run The Product Proof

```bash
uv run mke demo --verify
```

Expected output includes these phase lines:

```text
mke demo --verify
phase=ingest_initial status=ok
phase=failed_reprocess status=ok active_publication_impact=unchanged
phase=retry_publish status=ok
phase=ingest_video status=ok
phase=cleanup status=ok
result=passed duration_ms=<milliseconds>
```

The demo uses a temporary SQLite workspace, cleans it up before exit, and is expected to complete
in a few seconds on a local development machine. It makes no network calls.

For bounded v0.1.4 direct audio, the first checkpoint is also model-free:

```bash
UV_OFFLINE=1 uv run mke proof direct-audio --json
```

Then follow [Use bounded direct audio](../how-to/use-direct-audio.md) sequentially through explicit
preparation, cache-only doctor, `interview-excerpt.m4a` ingest, timestamp Evidence, Search/Ask, and
explicit Export v2. That route states where separate download and terminal real-ASR authorization
is required; it does not silently acquire a model.

## Run Development Checks

```bash
uv run pytest -q
uv run ruff check .
uv run pyright
uv build
uv run mke
```

The build command creates an sdist and wheel under `dist/`. The final command prints:

```text
multimodal-knowledge-engine: bootstrap stage
```

## Record The Chinese Retrieval Baseline

From a checkout with a warm `uv` dependency cache:

```bash
uv sync --locked &&
uv run mke eval retrieval-chinese \
  --protocol tests/fixtures/retrieval-chinese-v1/protocol.json
```

The target is 2–5 minutes. Human mode writes four bounded progress phases to stderr, then stdout
begins:

```text
mke eval retrieval-chinese
integrity_status=passed quality_status=baseline_recorded quality_gate=none
e3b_decision=<eligible|not_justified> reason=<stable_reason>
documents=5 queries=48 development=24 holdout=24 duration_ms=<n>
```

`integrity_status=passed` means the protocol, fixtures, partition isolation, active Evidence,
FTS5 projection, determinism, and rank evidence were trustworthy. It does not mean the observed
quality is acceptable. See
[Run The Chinese Retrieval Evaluation](../how-to/run-chinese-retrieval-evaluation.md) for metrics,
artifact validation, and recovery.

## Try Bounded CJK Search

Run the temporary-database demo for real PDF ingest, CJK Search/Ask, refusal, and rollback:

```bash
uv run python scripts/cjk_active_scan_demo.py
```

For an owned database, select `cjk-active-scan-overlap-v1` before the command or MCP server name.
See [Enable Bounded CJK Retrieval](../how-to/enable-cjk-retrieval.md) for doctor, rebuild, limits,
and rollback.

## Try The Lower-Level Ingest Commands

```bash
uv run mke --db .tmp/mke.sqlite ingest tests/fixtures/pdf/text-layer.pdf
uv run mke --db .tmp/mke.sqlite ingest tests/fixtures/video/short-audio.mp4
uv run mke --db .tmp/mke.sqlite search trustworthy
uv run mke --db .tmp/mke.sqlite search timestamp
uv run mke --db .tmp/mke.sqlite ask "publication active"
uv run mke --db .tmp/mke.sqlite run get <run_id>
```

This path supports deterministic text-layer PDFs, the documented short MP4 fixture profile with a
local transcript sidecar, active Publication Search, and local stdio MCP access through
`mke mcp`. `mke ask` is evidence-only: it reports cited active Evidence or
`insufficient_evidence`, without model-generated answers. This path does not cover scanned-PDF
OCR, long videos, bundled speech-model transcription, generative Ask, HTTP, workspace UI, hosted
coordination, or multi-worker runtime behavior. The optional local-command transcript smoke command
is separate from this deterministic getting-started path.

## Optional: Verify Real Local Transcription

After the deterministic proof passes, follow
[Use Local Transcription](../how-to/use-local-transcription.md) to install the optional
`transcription` extra, set `MKE_MODEL_CACHE` to an operator-controlled directory outside the
repository, and explicitly prepare the exact model revision. Then run the real proof cache-only:

```bash
HF_HUB_OFFLINE=1 uv run mke proof transcription-run \
  --fixture tests/fixtures/video/spoken-evidence.mp4 \
  --model-cache "$MKE_MODEL_CACHE" \
  --json
```

This path is optional and separate from required CI. It validates real local ASR, timestamp
Evidence, Search, and evidence-only Ask without turning one transcript or duration into a quality
or performance claim.
