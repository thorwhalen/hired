"""A render manifest next to each written document, so a message can pin the exact version.

``<output>.manifest.json`` records the document's path, sha256, when it was built, what it
was tailored for, which template made it and a hash of the content and rendering settings it came from (taken after the content is
normalised, so only this package can recompute it). ``command`` is filled only by a
caller that passes it.
:func:`verify_manifest` recomputes the document's hash, so a stale or replaced file is
caught. The manifest says nothing about the document's text.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

MANIFEST_SUFFIX = ".manifest.json"
CHUNK_BYTES = 1 << 20


def manifest_path(document: str | Path) -> Path:
    """Where the manifest of ``document`` lives: the same path plus ``.manifest.json``."""
    document = Path(document)
    return document.with_name(document.name + MANIFEST_SUFFIX)


def sha256_of_file(path: str | Path) -> str:
    """The sha256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_of_data(data: Any) -> str:
    """The sha256 of ``data`` as canonical JSON (sorted keys), for the inputs of a render."""
    text = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_manifest(
    document: str | Path,
    *,
    inputs: Any = None,
    template: str | None = None,
    tailored_for: str | None = None,
    command: str | None = None,
    built_at: dt.datetime | None = None,
) -> Path:
    """Write ``<document>.manifest.json`` and return its path.

    :param inputs: everything the document was rendered from (hashed, never stored).
    :param template: the theme or template name that rendered it (a name, never a path).
    :param tailored_for: what the document was tailored for, in words.
    :param command: the command line that produced it, when there is one.
    """
    document = Path(document)
    built_at = built_at or dt.datetime.now(dt.timezone.utc)
    if built_at.tzinfo is not None:  # a naive time is taken to be UTC already
        built_at = built_at.astimezone(dt.timezone.utc)
    record = {
        "path": document.name,
        "sha256": sha256_of_file(document),
        "built_at": built_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tailored_for": tailored_for,
        "template": template,
        "inputs_sha256": sha256_of_data(inputs) if inputs is not None else None,
        "command": command,
    }
    target = manifest_path(document)
    fd, scratch = tempfile.mkstemp(dir=target.parent, prefix=target.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(record, indent=2) + "\n")
        os.replace(scratch, target)  # a reader never sees half a manifest
    finally:
        if os.path.exists(scratch):
            os.unlink(scratch)
    return target


def verify_manifest(document: str | Path) -> dict[str, Any]:
    """The manifest of ``document``, with ``verified`` (does the file still match its hash).

    Raises ``FileNotFoundError`` when there is no manifest next to the document.
    """
    document = Path(document)
    target = manifest_path(document)
    if not target.is_file():
        raise FileNotFoundError(f"No manifest next to {document}: expected {target}")
    record: Mapping[str, Any] = json.loads(target.read_text(encoding="utf-8"))
    actual = sha256_of_file(document)
    return {
        **record,
        "actual_sha256": actual,
        "verified": actual == record.get("sha256"),
    }
