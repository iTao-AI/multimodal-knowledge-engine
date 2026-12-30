"""Explicit local reader entry point."""

import argparse
import json
import sys
from typing import Any

from mke.adapters.sqlite import EvidenceResponseTooLargeError
from mke.application.revisit import MAX_NOTE_BYTES, NoteTooLarge, Reading, read_note
from mke.interfaces.revisit_schemas import NoteResult, RevisitResponse


def error_payload(error: Exception) -> dict[str, Any]:
    if isinstance(error, NoteTooLarge):
        return dict(
            ok=False,
            problem="note_too_large",
            cause="note limits exceeded",
            active_publication_impact="unchanged",
            next_step="split_note",
        )
    large = isinstance(error, EvidenceResponseTooLargeError)
    return dict(
        ok=False,
        problem="scope_too_large" if large else "revisit_unavailable",
        cause="reader limits exceeded" if large else "cannot verify scope or selection",
        active_publication_impact="unchanged",
        next_step="narrow_source_scope" if large else "check_scope_and_restart_read",
    )


def run_revisit(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    if args.listen:
        if args.json_output or not args.original_root or args.offset or args.snapshot:
            parser.error("--listen requires --original-root and no JSON continuation options")
    elif not args.json_output or args.original_root:
        parser.error("use --json for literal search and references, --original-root with --listen")
    ids = None if args.all_active else tuple(args.source_id)
    try:
        if args.note is not None:
            if args.note != "-" or args.offset or args.snapshot or args.limit != 6:
                parser.error("use --note - with stdin only, continue each item via --reference")
            raw = sys.stdin.buffer.read(MAX_NOTE_BYTES + 1)
            if len(raw) > MAX_NOTE_BYTES:
                raise NoteTooLarge
            note = NoteResult.model_validate(
                read_note(args.db, raw.decode("utf-8"), source_ids=ids)
            )
            encoded = note.model_dump_json()
            if len(encoded.encode()) > 1024 * 1024:
                raise NoteTooLarge
            print(encoded)
            return 0 if note.total and not note.needs_attention else 3
        ref = sys.stdin.read(4097) if args.reference == "-" else args.reference
        reader = Reading.load(args.db, source_ids=ids, reference=ref)
        if args.listen:
            from mke.interfaces.reader import listen

            return listen(args.db, ids, args.original_root)
        if ref is None:
            result = reader.literal(
                args.literal, limit=args.limit, offset=args.offset, snapshot=args.snapshot
            )
        else:
            result = reader.reopen(limit=args.limit, offset=args.offset, snapshot=args.snapshot)
        encoded = RevisitResponse.model_validate(result).model_dump_json()
        if len(encoded.encode()) > 131072:
            raise EvidenceResponseTooLargeError
        print(encoded)
        return 0
    except Exception as exc:
        print(json.dumps(error_payload(exc)))
        return 1
