"""Capture the public Evidence tour from a temporary, provider-free Library."""

from __future__ import annotations

import argparse
import base64
import json
import shutil
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from build_compiled_library_viewer import build_viewer
from compiled_library_export_consumer_v3 import load_validated_export

from mke.application import KnowledgeEngine, PdfIngestError
from mke.domain import FailurePoint, RunState
from mke.interfaces.library_export import run_library_export

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "tests/fixtures/agent-context-unit-v2/holdout/prc-data-security-law.pdf"
VIDEO = ROOT / "tests/fixtures/video/short-audio.mp4"
PDF_QUERY = "风险评估报告"
VIDEO_QUERY = "timestamp proof"
EMPTY_QUERY = "量子仓储额度"
PDF_PAGE = 4


def capture(output: Path) -> None:
    output.mkdir()
    with fitz.open(PDF) as document:
        page = document[PDF_PAGE - 1]
        # This two-column document needs a bounded, visually checked excerpt.
        paragraph = fitz.Rect(0, 76, page.rect.width / 2, 131)
        excerpt = "".join(page.get_text(clip=paragraph).splitlines()).strip()
        assert PDF_QUERY in excerpt and excerpt.startswith("第三十条")
        crop = fitz.Rect(0, 0, page.rect.width, page.rect.height / 2)
        page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=crop).save(
            output / "pdf-page-4.jpg", jpg_quality=86
        )

    with TemporaryDirectory(prefix="mke-evidence-tour-") as temporary:
        work = Path(temporary).resolve()
        database = work / "library.sqlite"
        engine = KnowledgeEngine(database)
        try:
            engine.ingest_pdf(PDF)
            engine.ingest_video(VIDEO)

            pdf_matches = engine.search_provenance_snapshot(PDF_QUERY).results
            video_matches = engine.search_provenance_snapshot(VIDEO_QUERY).results
            pdf = next(match for match in pdf_matches if match.result.page_number == PDF_PAGE)
            (video,) = video_matches
            assert video.result.locator_kind == "timestamp_ms"
            assert (video.result.locator_start, video.result.locator_end) == (1200, 2200)

            before = engine.observe_active_publications()
            try:
                engine.reprocess_pdf(PDF, failure_point=FailurePoint.BEFORE_VALIDATION)
            except PdfIngestError as error:
                assert error.run_id is not None
                failed = engine.get_run(error.run_id)
            else:
                raise RuntimeError("the injected PDF Run unexpectedly succeeded")

            after = engine.observe_active_publications()
            after_matches = engine.search_provenance_snapshot(PDF_QUERY).results
            assert failed.state == RunState.FAILED
            assert failed.source_id == pdf.result.source_id
            assert failed.run_id != pdf.run_id
            assert before == after and pdf_matches == after_matches
            after_pdf = next(
                match
                for match in after_matches
                if match.result.evidence_id == pdf.result.evidence_id
            )

            empty = engine.ask(EMPTY_QUERY)
            assert empty.answer_status == "insufficient_evidence" and not empty.evidence
        finally:
            engine.close()

        export_path = work / "compiled"
        if run_library_export(
            database, export_path.name, json_output=True, format_version="v3", parent=work
        ):
            raise RuntimeError("could not export the active Library")

        export = load_validated_export(export_path)
        rows = {row["evidence_id"]: row for source in export.sources for row in source.evidence}
        for match in (pdf, video):
            row = rows[match.result.evidence_id]
            assert row["text"] == match.result.text
            assert row["source_id"] == match.result.source_id
            assert row["publication_id"] == match.result.publication_id
            assert row["content_fingerprint"] == match.content_fingerprint
            assert row["run_id"] == match.run_id
            assert row["publication_revision"] == match.publication_revision

        build_viewer(export_path, output / "library-viewer.html")
        receipt = {
            "pdf": {
                "file": PDF.name,
                "query": PDF_QUERY,
                "excerpt": excerpt,
                "citation": rows[pdf.result.evidence_id],
            },
            "video": {
                "file": VIDEO.name,
                "query": VIDEO_QUERY,
                "audio_data_url": "data:audio/mp4;base64,"
                + base64.b64encode(VIDEO.read_bytes()).decode("ascii"),
                "citation": rows[video.result.evidence_id],
            },
            "failure": {
                "run_id": failed.run_id,
                "run_state": failed.state.value,
                "active_publication_impact": "unchanged",
                "before": {
                    **asdict(before),
                    "publication_id": pdf.result.publication_id,
                    "evidence_id": pdf.result.evidence_id,
                },
                "after": {
                    **asdict(after),
                    "publication_id": after_pdf.result.publication_id,
                    "evidence_id": after_pdf.result.evidence_id,
                },
            },
            "empty": {
                "query": EMPTY_QUERY,
                "answer_status": empty.answer_status,
                "evidence_count": len(empty.evidence),
            },
        }
        encoded = json.dumps(receipt, ensure_ascii=False, indent=2, allow_nan=False)
        (output / "capture.js").write_text(
            f"/* Generated by scripts/capture_evidence_tour.py. */\n"
            f"const evidenceTourCapture = {encoded.rstrip()};\n",
            encoding="utf-8",
        )

    for path in (PDF, VIDEO):
        shutil.copyfile(path, output / path.name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new destination directory")
    capture(parser.parse_args().output.resolve())


if __name__ == "__main__":
    main()
