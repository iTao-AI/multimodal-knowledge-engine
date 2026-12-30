"""Bound PDF reading to the operator's directory. Never open a path from a note."""

import os
import stat
from hashlib import sha256
from pathlib import Path
from typing import Any

import pymupdf

MAX_FILE = 32 * 1024 * 1024
MAX_READ = 256 * 1024 * 1024
MAX_ENTRIES = 2048
MAX_EDGE = 1800


class OriginalDirectory:
    def __init__(self, root: Path):
        self.root = root.resolve(strict=True)
        self.identity = self.root.stat()
        if not stat.S_ISDIR(self.identity.st_mode):
            raise ValueError("invalid original directory")

    def _find(self, fingerprint: str) -> bytes | None:
        # Bind every traversal to the same directory identity. No symlink descent.
        root = os.open(self.root, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            if not os.path.samestat(self.identity, os.fstat(root)):
                return None
            remaining = MAX_READ
            entries = MAX_ENTRIES
            for path, dirs, names, fd in os.fwalk(".", dir_fd=root, follow_symlinks=False):
                entries -= len(dirs) + len(names)
                if entries < 0 or path.count("/") > 16:
                    return None
                for name in sorted(names):
                    if not name.lower().endswith(".pdf"):
                        continue
                    try:
                        with os.fdopen(
                            os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd),
                            "rb",
                        ) as stream:
                            info = os.fstat(stream.fileno())
                            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE:
                                continue
                            if info.st_size > remaining:
                                return None
                            data = stream.read(min(MAX_FILE, remaining) + 1)
                            remaining -= len(data)
                            if len(data) != info.st_size or remaining < 0:
                                return None
                            if "sha256:" + sha256(data).hexdigest() == fingerprint:
                                return data
                    except OSError:
                        continue
        finally:
            os.close(root)
        return None

    def render(self, fingerprint: str, number: int) -> bytes | None:
        try:
            data = self._find(fingerprint)
            if data is None:
                return None
            doc: Any = pymupdf.open(stream=data, filetype="pdf")
            try:
                if doc.is_encrypted or not doc.is_pdf or not 1 <= number <= doc.page_count:
                    return None
                page = doc.load_page(number - 1)
                scale = MAX_EDGE / max(page.rect.width, page.rect.height)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, annots=True)
                png: bytes = pix.tobytes("png")
                return png if len(png) <= 4 * 1024 * 1024 else None
            finally:
                doc.close()
        except Exception:
            return None
