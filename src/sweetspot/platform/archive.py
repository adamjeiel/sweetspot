# SPDX-License-Identifier: GPL-3.0-only
"""Zip files that carry a checksum for every entry."""

import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

MANIFEST = "manifest.json"


def write_archive(destination: Path, entries: dict[str, Path]) -> None:
    """Create the archive completely or not at all. Keys are names inside it."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=destination.parent, suffix=".tmp")
    os.close(handle)
    temporary = Path(name)
    try:
        checksums = {}
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for entry, source in entries.items():
                data = source.read_bytes()
                checksums[entry] = hashlib.sha256(data).hexdigest()
                archive.writestr(entry, data)
            archive.writestr(MANIFEST, json.dumps(checksums))
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def extract_archive(source: Path, folder: Path) -> list[str]:
    """Extract after checking names and checksums. Raises ValueError if unsafe."""
    with zipfile.ZipFile(source) as archive:
        checksums = json.loads(archive.read(MANIFEST))
        if not isinstance(checksums, dict):
            raise ValueError("bad manifest")
        for entry, checksum in checksums.items():
            path = PurePosixPath(entry)
            # A crafted name such as "../x" could write outside the folder.
            if path.is_absolute() or ".." in path.parts or "\\" in entry or ":" in entry:
                raise ValueError("unsafe entry name")
            data = archive.read(entry)
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError("checksum mismatch")
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_bytes(data)
    return list(checksums)
