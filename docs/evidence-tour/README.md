# Interactive Evidence tour

Open the [public tour](https://itao-ai.github.io/multimodal-knowledge-engine/) or open
[index.html](./index.html) from the source checkout. Copy the whole directory to run
the Chinese tour without a server. The exported [Viewer](./library-viewer.html) is also
a standalone HTML file. Browser clipboard permissions vary. The tour offers selectable
citation JSON when direct clipboard access is blocked.

GitHub Pages publishes the allowlisted files from this directory. After CI passes on the
default-branch commit, dispatch the `Evidence Tour Pages` workflow on `main` with that full
commit SHA as its `commit` input. The site is a static replay from the source checkout.
The runtime release is tracked in
[Releases](https://github.com/iTao-AI/multimodal-knowledge-engine/releases/latest).

The tour replays one provider-free local capture using the checkout's MKE engine and
real Compiled Library Export v3. Its PDF uses the [public document already recorded by
the repository](../../tests/fixtures/agent-context-unit-v2/holdout/source-receipts.json).
The citation contains the exact stored page text and provenance. The original PDF
preview and a left-column excerpt show the reading order of the source page.

The timestamp is taken from the [repository's sidecar-backed media fixture](../../tests/fixtures/video/README.md).
The MP4 plays a generated test tone, with separate sample transcript text. The failed
Run is a second processing attempt against the same PDF with a failure injected before
validation. The script compares the same query and all active Publications before and
after. The no-match Ask searches for a term deliberately missing from the two sources.

## Rebuild the capture

Run the following from the repository root with the existing locked dependencies.
The destination parent must already exist and the destination path must be new.

```sh
PYTHONPATH=src .venv/bin/python scripts/capture_evidence_tour.py artifacts/evidence-tour-capture
```

Copy the five generated files into this directory to update the capture. A fresh Library
creates fresh Source, Publication, Run and Evidence IDs, so independent captures have
different IDs. Within one capture, the Viewer, Search and both sides of the failure
comparison must agree. Source files and their digests remain identical across captures.
