"""Temporary same-origin loopback viewer. No media uploads or file routes."""

from __future__ import annotations

import base64
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from mke.adapters.pdf.original import OriginalDirectory
from mke.application.revisit import NoteTooLarge, Reading, read_note
from mke.interfaces.revisit import error_payload
from mke.revisit import selection_context


class Request(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    action: Literal["literal", "open", "page", "cite", "note"]
    note: str | None = None
    reference: str | None = Field(default=None, max_length=4096)
    query: str = Field(default="", max_length=128)
    offset: int = Field(default=0, ge=0)
    snapshot: str | None = Field(default=None, max_length=80)
    require_active: bool = False
    edition: str | None = Field(default=None, max_length=80)
    start: int | None = None
    end: int | None = None


class Reader:
    def __init__(self, db: Path, ids: tuple[str, ...] | None, root: Path):
        self.db = db.resolve(strict=True)
        self.ids = ids
        self.directory = OriginalDirectory(root)

    def read(self, req: Request) -> dict[str, Any]:
        if req.action == "note":
            if req.note is None:
                raise ValueError("missing note")
            return read_note(self.db, req.note, source_ids=self.ids)
        reading = Reading.load(self.db, source_ids=self.ids, reference=req.reference)
        edition = reading.edition
        if req.edition is not None and edition != req.edition:
            raise ValueError("active snapshot changed")
        boundary = "selected_sources" if self.ids else "all_active"
        if req.action == "literal":
            return reading.literal(req.query, offset=req.offset, snapshot=req.snapshot) | {
                "boundary": boundary,
                "edition": edition,
            }
        original = reading.original
        c = reading.citation
        if not original or not c:
            raise ValueError("no reference")
        if req.action == "cite":
            if req.start is None or req.end is None:
                raise ValueError("missing bounds")
            return original.citation(reading.binding, c["query"], req.start, req.end)
        if req.action == "open":
            result = reading.reopen(offset=req.offset, snapshot=req.snapshot)
            for item in result["candidates"]:
                page = reading.pages[item["evidence"]["evidence_id"]]
                link = page.match(reading.binding, c["query"], phrase=item["overlap"])
                item.update(reference=link["reference"], name=page.name)
            result["boundary"] = boundary
            result["edition"] = edition
            result["original"].update(name=original.name, reference=c["reference"])
            return result
        d = original.record.evidence
        if req.require_active and d.evidence_id not in reading.pages:
            raise ValueError("inactive candidate")
        png = None
        if d.locator.kind == "page":
            png = self.directory.render(d.content_fingerprint, d.locator.start)
        return dict(
            citation=c,
            selection_context=selection_context(original.record.text, c["start"], c["end"]),
            text=original.record.text,
            state="active" if d.evidence_id in reading.pages else "historical_only",
            image=base64.b64encode(png).decode() if png else None,
            verification="verified_pdf" if png else "stored_text_only",
        )


def listen(db: Path, ids: tuple[str, ...] | None, root: Path) -> int:
    reader = Reader(db, ids, root)
    prefix = "/" + secrets.token_urlsafe(32) + "/"
    gate = threading.Lock()
    assets = Path(__file__).with_name("reader_assets")
    files = {
        prefix: (assets / "index.html", "text/html"),
        prefix + "reader.js": (assets / "reader.js", "text/javascript"),
        prefix + "note.js": (assets / "note.js", "text/javascript"),
        prefix + "reader.css": (assets / "reader.css", "text/css"),
    }

    content = {route: (asset.read_bytes(), mime) for route, (asset, mime) in files.items()}

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, format: str, *args: Any) -> None:
            pass

        def respond(
            self, data: bytes = b"", mime: str = "application/json", code: int = 200
        ) -> None:
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "img-src data:; connect-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.headers.get("Host") != host or self.path not in files:
                return self.respond(code=404)
            data, mime = content[self.path]
            self.respond(data, mime)

        def do_POST(self) -> None:
            if (
                self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.path != prefix + "read"
                or self.headers.get("Content-Type") != "application/json"
                or "Transfer-Encoding" in self.headers
            ):
                return self.respond(code=403)
            try:
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 400000:
                    raise NoteTooLarge
                req = Request.model_validate_json(self.rfile.read(size))
                if req.action != "note" and size > 32768:
                    return self.respond(code=413)
                # PyMuPDF does not support concurrent use. Never queue unbounded reads.
                if not gate.acquire(timeout=5):
                    return self.respond(code=503)
                try:
                    result = reader.read(req)
                finally:
                    gate.release()
                payload = json.dumps(result, ensure_ascii=False).encode()
                if len(payload) > 7 * 1024 * 1024:
                    return self.respond(code=413)
            except Exception as exc:
                return self.respond(json.dumps(error_payload(exc)).encode(), code=400)
            self.respond(payload)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        print(f"http://{host}{prefix}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
