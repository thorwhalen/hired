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


def test_manifest_leaves_out_content_and_paths(tmp_path):
    tpl = tmp_path / "my-template.html"
    tpl.write_text("<html>{{ basics.name }}</html>")
    out = tmp_path / "cv.html"
    mk_resume(CONTENT, {"format": "html", "custom_template": str(tpl)}, output_path=str(out))
    text = manifest_path(out).read_text()
    assert "A Person" not in text and str(tmp_path) not in text
    assert json.loads(text)["template"] == "my-template.html"


def test_inputs_hash_follows_content_and_rendering(tmp_path):
    a, b, c = (tmp_path / n for n in ("a.html", "b.html", "c.html"))
    mk_resume(CONTENT, {"format": "html"}, output_path=str(a))
    mk_resume(CONTENT, {"format": "html", "lang": "fr"}, output_path=str(b))
    mk_resume({"basics": {"name": "Other"}}, {"format": "html"}, output_path=str(c))
    assert len({verify_manifest(p)["inputs_sha256"] for p in (a, b, c)}) == 3


def test_an_unwritable_manifest_does_not_lose_the_render(tmp_path):
    out = tmp_path / ("x" * 250 + ".html")  # the .manifest.json suffix pushes the name past the limit
    with pytest.warns(UserWarning, match="not its manifest"):
        result = mk_resume(CONTENT, {"format": "html"}, output_path=str(out))
    assert result and out.exists()


def test_cli_manifest_fails_on_a_mismatch(tmp_path):
    from hired.cli import manifest

    out = tmp_path / "cv.html"
    mk_resume(CONTENT, {"format": "html"}, output_path=str(out))
    assert manifest(str(out))["verified"] is True
    out.write_bytes(b"changed")
    with pytest.raises(ValueError, match="does not match its manifest"):
        manifest(str(out))


def test_mapping_proxy_labels_and_utc_stamp_and_no_scratch_file(tmp_path):
    import datetime as dt
    from types import MappingProxyType

    from hired.manifest import write_manifest

    out = tmp_path / "cv.html"
    mk_resume(
        CONTENT, {"format": "html", "labels": MappingProxyType({"work": "Teaching"})},
        output_path=str(out),
    )
    assert verify_manifest(out)["verified"]
    paris = dt.timezone(dt.timedelta(hours=1))
    write_manifest(out, built_at=dt.datetime(2026, 1, 1, 12, tzinfo=paris))
    assert verify_manifest(out)["built_at"] == "2026-01-01T11:00:00Z"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["cv.html", "cv.html.manifest.json"]
