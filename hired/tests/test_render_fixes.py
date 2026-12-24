"""Regression tests: fallback PDF, label sets, education, RenderCV input, registry, custom templates."""

import re
import warnings
from pathlib import Path

import pytest

import hired.renderers.html as html_module
import hired.renderers.rendercv as rendercv_module
from hired import render as render_module
from hired.base import RendererRegistry, RenderingConfig
from hired.tools import mk_resume
from hired.util import normalize_and_validate_resume


def _fallback_pdf(monkeypatch, html: str) -> bytes:
    monkeypatch.setattr(html_module, "_load_weasyprint", lambda: None)
    with pytest.warns(RuntimeWarning):
        return html_module.html_to_pdf(html, None)


def test_fallback_pdf_has_leading_and_hides_style_and_title(monkeypatch) -> None:
    pdf = _fallback_pdf(
        monkeypatch,
        "<head><title>TITLE</title><style>p {color: red}</style></head>"
        "<body><h1>Name</h1><p>Summary</p></body>",
    )
    assert b" 14 TL " in pdf
    assert b"(Name) Tj T* (Summary) Tj" in pdf
    assert b"color" not in pdf and b"TITLE" not in pdf


def test_fallback_pdf_keeps_non_ascii_text(monkeypatch) -> None:
    pdf = _fallback_pdf(monkeypatch, "<p>Zoé — (x) \\ Łódź</p>")
    assert b"/Encoding /WinAnsiEncoding" in pdf
    assert "(Zoé — \\(x\\) \\\\ ?ód?) Tj".encode("cp1252") in pdf


def test_fallback_pdf_composes_accents(monkeypatch) -> None:
    pdf = _fallback_pdf(monkeypatch, "<p>Zoe\u0301</p>")
    assert "(Zo\u00e9) Tj".encode("cp1252") in pdf


def test_fallback_pdf_paginates_long_text(monkeypatch) -> None:
    pdf = _fallback_pdf(monkeypatch, "<p>word</p>" * 1500 + "<p>THE END</p>")
    assert b"THE END" in pdf
    assert b"/Count 31 " in pdf  # 1501 lines, 49 a page
    start = int(pdf.rsplit(b"startxref\n", 1)[1].split()[0])
    assert pdf[start:].startswith(b"xref")
    offsets = re.findall(rb"(\d{10}) 00000 n", pdf)
    for number, offset in enumerate(offsets, 1):
        assert pdf[int(offset) :].startswith(b"%d 0 obj" % number)


@pytest.mark.parametrize("patents", [{"patents": []}, {}])
def test_a_label_for_an_empty_or_absent_section_is_unused(patents) -> None:
    content = {"basics": {"name": "A"}, "work": [{"name": "w"}], **patents}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = mk_resume(content, {"format": "html", "labels": {"patents": "Brevets"}})
    assert b"Brevets" not in out
    messages = [str(w.message) for w in caught]
    assert any("patents" in m for m in messages) == (not patents)


@pytest.mark.parametrize(
    "theme", ["default", "minimal", "awesomecv-lite", "elegant", "startbootstrap"]
)
@pytest.mark.parametrize(
    "dates, shown",
    [
        ({}, None),
        ({"startDate": "2010-09-01"}, "2010-09-01"),
        ({"endDate": "2014-06-30"}, "2014-06-30"),
        ({"startDate": "2010-09-01", "endDate": "2014-06-30"}, "2010-09-01 — 2014-06-30"),
    ],
)
def test_education_shows_degree_and_only_the_dates_it_has(theme, dates, shown) -> None:
    entry = {"institution": "UNI", "studyType": "DEGREE", "area": "AREA", **dates}
    out = mk_resume({"education": [entry]}, {"format": "html", "theme": theme}).decode()
    section = out[out.index('<li class="edu-entry">') :].split("</li>")[0]
    assert "DEGREE" in section and "AREA" in section
    assert re.findall(r"<small>(.*?)</small>", section) == ([shown] if shown else [])
    assert ("—" in section) == ("startDate" in dates and "endDate" in dates)


@pytest.mark.parametrize("theme", ["awesomecv-lite", "elegant", "startbootstrap"])
@pytest.mark.parametrize(
    "dates, shown",
    [
        ({"startDate": "2010-09-01"}, "2010-09-01 — Present"),
        ({"endDate": "2014-06-30"}, "2014-06-30"),
        ({"startDate": "2010-09-01", "endDate": "2014-06-30"}, "2010-09-01 — 2014-06-30"),
    ],
)
def test_a_job_shows_only_the_dates_it_has(theme, dates, shown) -> None:
    entry = {"name": "ACME", "position": "ENGINEER", **dates}
    out = mk_resume({"work": [entry]}, {"format": "html", "theme": theme}).decode()
    assert f">{shown}</" in out


def test_rendercv_input_takes_dates_and_leaves_the_callers_dict(monkeypatch) -> None:
    monkeypatch.setattr(rendercv_module, "RENDERCV_AVAILABLE", True)
    renderer = rendercv_module.RenderCVRenderer()
    model = normalize_and_validate_resume(
        {"basics": {"name": "A"}, "certificates": [{"name": "C", "date": "2020-01-02"}]},
        strict=False,
    )
    converted = renderer._content_to_json_resume_robust(model)
    assert converted["certificates"][0]["date"] == "2020-01-02"

    raw = {"basics": {"name": "A"}, "work": [{}]}
    renderer._content_to_json_resume_robust(raw)
    assert raw == {"basics": {"name": "A"}, "work": [{}]}


def test_a_custom_renderer_registered_first_keeps_the_defaults(monkeypatch) -> None:
    registry = RendererRegistry()
    monkeypatch.setattr(render_module, "get_renderer_registry", lambda: registry)

    class Mine:
        def render(self, content, config):
            return b"mine"

    registry.register("txt", Mine)
    registry.register("html", Mine)
    assert isinstance(render_module._get_renderer_for_format("txt"), Mine)
    assert isinstance(render_module._get_renderer_for_format("html"), Mine)
    pdf = render_module._get_renderer_for_format("pdf")
    assert isinstance(pdf, html_module.HTMLRenderer)
    with pytest.raises(ValueError, match="No renderer registered"):
        render_module._get_renderer_for_format("docx")


@pytest.mark.parametrize("as_given", [str, Path])
def test_a_mistyped_custom_template_warns(tmp_path, as_given) -> None:
    config = RenderingConfig(format="html", custom_template=as_given(tmp_path / "no.html"))
    with pytest.warns(UserWarning, match="neither a file nor a template"):
        assert b"<h1>A</h1>" in mk_resume({"basics": {"name": "A"}}, config)


def test_a_named_custom_template_that_fails_raises(tmp_path) -> None:
    (tmp_path / "broken.html").write_text("{{ undefined_fn() }}")
    themes = html_module.ThemeRegistry(themes_path=str(tmp_path))
    renderer = html_module.HTMLRenderer(theme_registry=themes)
    config = RenderingConfig(format="html", custom_template="broken.html")
    with pytest.raises(Exception, match="undefined_fn"):
        renderer.render({"basics": {"name": "A"}}, config)


@pytest.mark.parametrize("theme", ["default", "minimal", "elegant", "startbootstrap"])
def test_html_carries_the_chosen_css(theme) -> None:
    css = 'p > a {font-family: "X Y"} /* </style> */'
    config = RenderingConfig(format="html", theme=theme, custom_css=css)
    out = mk_resume({"basics": {"name": "A"}}, config).decode()
    head = out.split("</head>")[0]
    assert head.endswith('<style>p > a {font-family: "X Y"} /* <\\/style> */</style>')


def test_html_carries_the_stylesheet_of_its_theme() -> None:
    css = html_module.ThemeRegistry()["startbootstrap"]["css"]
    out = mk_resume({"basics": {}}, {"format": "html", "theme": "startbootstrap"}).decode()
    assert css and f"<style>{css}</style></head>" in out


def test_css_leaves_text_that_is_not_html_as_it_is(tmp_path) -> None:
    (tmp_path / "cv.md").write_text("# {{ basics.name }}")
    config = RenderingConfig(
        format="html", custom_template=str(tmp_path / "cv.md"), custom_css="p {}"
    )
    assert mk_resume({"basics": {"name": "A"}}, config) == b"# A"


def test_css_goes_in_the_head_itself(tmp_path) -> None:
    head = '<HEAD><!-- </head> --><script>let s = "</head>"</script>'
    (tmp_path / "cv.html").write_text(head + "</HEAD><p>x</p>")
    config = RenderingConfig(
        format="html", custom_template=str(tmp_path / "cv.html"), custom_css="p {}"
    )
    out = mk_resume({"basics": {"name": "A"}}, config).decode()
    assert out == head + "<style>p {}</style></HEAD><p>x</p>"
