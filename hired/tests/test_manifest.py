"""The render manifest: written next to a rendered document, and verifiable."""

import json

import pytest

from hired.manifest import manifest_path, verify_manifest
from hired.tools import mk_resume

CONTENT = {"basics": {"name": "A Person", "email": "a@example.com"}}


def test_mk_resume_writes_a_manifest_that_verifies(tmp_path):
    out = tmp_path / "cv-example-role.html"
    mk_resume(CONTENT, {"format": "html"}, output_path=str(out), tailored_for="Example role")
    record = json.loads(manifest_path(out).read_text())
    assert record["path"] == "cv-example-role.html"
    assert record["tailored_for"] == "Example role"
    assert record["template"] == "default" and len(record["inputs_sha256"]) == 64
    assert verify_manifest(out)["verified"] is True


def test_a_replaced_document_fails_verification(tmp_path):
    out = tmp_path / "cv.html"
    mk_resume(CONTENT, {"format": "html"}, output_path=str(out))
    out.write_bytes(b"another file")
    assert verify_manifest(out)["verified"] is False


def test_no_manifest_without_output_path_or_when_off(tmp_path):
    mk_resume(CONTENT, {"format": "html"})
    out = tmp_path / "cv.html"
    mk_resume(CONTENT, {"format": "html"}, output_path=str(out), write_manifest=False)
    assert not manifest_path(out).exists()
    with pytest.raises(FileNotFoundError):
        verify_manifest(out)


def test_same_inputs_same_hash(tmp_path):
    a, b = tmp_path / "a.html", tmp_path / "b.html"
    mk_resume(CONTENT, {"format": "html"}, output_path=str(a))
    mk_resume(CONTENT, {"format": "html"}, output_path=str(b))
    assert verify_manifest(a)["inputs_sha256"] == verify_manifest(b)["inputs_sha256"]
