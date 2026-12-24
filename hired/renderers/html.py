"""HTML renderer implementation using Jinja2 templates."""

from typing import Any
from collections.abc import Iterable, Iterator, Mapping
import re, os, sys, textwrap, unicodedata, warnings, importlib
from functools import lru_cache
from pathlib import Path
import html as html_mod
from html.parser import HTMLParser
from collections.abc import Mapping as ABCMapping
from hired.base import Renderer, RenderingConfig
from hired.labels import html_lang, section_labels
from hired.util import with_employer_name

__all__ = ["ThemeRegistry", "HTMLRenderer", "html_to_pdf"]

try:
    from jinja2 import (
        Environment,
        FileSystemLoader,
        TemplateNotFound,
        select_autoescape,
    )
except (
    ImportError
) as e:  # pragma: no cover - jinja2 should be present or this errors clearly
    raise RuntimeError("Jinja2 is required for rendering; please install jinja2") from e


# Minimal theme registry
class ThemeRegistry(ABCMapping[str, dict[str, Any]]):
    """Registry for available themes.

    Each theme is a mapping with keys:
        name: str
        template: str (filename relative to themes directory)
        css: str (raw CSS text, optional)
    """

    def __init__(self, *, themes_path: str | None = None) -> None:
        if themes_path is None:
            # Derive path relative to hired package
            import hired

            themes_path = os.path.join(os.path.dirname(hired.__file__), "themes")
        # Base themes path (packaged)
        packaged_themes = themes_path

        # Also consider themes shipped under hired/data/themes via util.themes_files
        extra_themes = None
        try:
            from hired.util import themes_files

            extra_themes = str(themes_files)
        except Exception:
            extra_themes = None

        # Build search path list for the Jinja loader
        search_paths = [packaged_themes]
        if extra_themes and os.path.isdir(extra_themes):
            search_paths.append(extra_themes)

        # The loader also searches the packaged themes dir, last: the data themes
        # include its partials, whatever ``themes_path`` is.
        partials_dir = os.path.join(os.path.dirname(__file__), os.pardir, "themes")
        self._themes_path = [*search_paths, os.path.normpath(partials_dir)]

        self._themes = {
            "default": {"template": "default.html", "css": ""},
            "minimal": {"template": "minimal.html", "css": ""},
        }

        # Auto-discover subdirectories under extra themes paths and register simple themes.
        candidate_names = [
            "default.html",
            "index.html",
        ]
        for base in search_paths or []:
            try:
                for entry in os.listdir(base):
                    p = os.path.join(base, entry)
                    if os.path.isdir(p) and entry not in self._themes:
                        # Look for a sensible template file inside the folder
                        found = None
                        for name in candidate_names:
                            candidate = os.path.join(p, name)
                            if os.path.exists(candidate):
                                found = name
                                break
                        if found:
                            # Register theme with a template path relative to the base
                            rel_template = os.path.join(entry, found)
                            self._themes[entry] = {"template": rel_template, "css": ""}
            except Exception:
                # ignore directories we cannot list
                pass

        # Attempt to load stylesheet content for discovered themes.
        # We look for common filenames inside the theme folder (styles.css, style.css)
        # or a sibling CSS named after the template (e.g. default.css).
        css_candidates = ["styles.css", "style.css"]
        for tname, meta in list(self._themes.items()):
            tpl = meta.get("template", "")
            if not tpl:
                # nothing to locate
                continue
            loaded_css = ""
            # If template is in a folder (folder/index.html), prefer folder/styles.css
            parts = tpl.split(os.path.sep)
            if len(parts) > 1:
                folder = parts[0]
                for base in search_paths or []:
                    try:
                        for css_name in css_candidates:
                            css_path = os.path.join(base, folder, css_name)
                            if os.path.exists(css_path):
                                try:
                                    with open(css_path, encoding="utf-8") as cf:
                                        loaded_css = cf.read()
                                except Exception:
                                    loaded_css = ""
                                break
                        if loaded_css:
                            break
                    except Exception:
                        continue
            else:
                # Template lives at root of a search path: look for a sibling CSS with same basename
                base_name = os.path.splitext(tpl)[0]
                for base in search_paths or []:
                    try:
                        # check common names first, then basename.css
                        for css_name in css_candidates + [f"{base_name}.css"]:
                            css_path = os.path.join(base, css_name)
                            if os.path.exists(css_path):
                                try:
                                    with open(css_path, encoding="utf-8") as cf:
                                        loaded_css = cf.read()
                                except Exception:
                                    loaded_css = ""
                                break
                        if loaded_css:
                            break
                    except Exception:
                        continue

            # Store CSS text (possibly empty) into theme metadata
            try:
                self._themes[tname]["css"] = loaded_css or ""
            except Exception:
                pass

    def __getitem__(self, theme_name: str) -> dict[str, Any]:
        try:
            return self._themes[theme_name]
        except KeyError:
            raise KeyError(
                f"No theme {theme_name!r}; available: {', '.join(sorted(self._themes))}. "
                "A theme folder needs a Jinja template (index.html)."
            ) from None

    def __iter__(self) -> Iterator[str]:
        return iter(self._themes)

    def __len__(self) -> int:
        return len(self._themes)

    @property
    def themes_path(self) -> str:
        return self._themes_path


_weasyprint_error: Exception | None = None  # why the last import failed


@lru_cache(maxsize=1)
def _load_weasyprint() -> Any:
    """Import WeasyPrint (the ``pdf`` extra) on first use; ``None`` if unusable.

    Imported lazily, never at module level, so ``import hired`` neither pays for
    WeasyPrint nor triggers its "could not import some external libraries" banner
    when the system libraries (cairo/pango) are missing. Any import failure
    (missing package or missing system libs) falls back to the minimal builder,
    and the error is kept so the fallback can say why.
    """
    global _weasyprint_error
    try:
        import weasyprint  # type: ignore
    except Exception as error:
        _weasyprint_error = error
        return None
    return weasyprint


HOMEBREW_LIB_DIR = (
    "/opt/homebrew/lib"  # where Homebrew puts pango/cairo on Apple silicon
)


def _homebrew_hint(error: Exception | None) -> str:
    """On macOS, how to fix WeasyPrint failing to load a Homebrew library (else '')."""
    if (
        sys.platform == "darwin"
        and os.path.isdir(HOMEBREW_LIB_DIR)
        and "library" in str(error)
        and not os.environ.get("DYLD_FALLBACK_LIBRARY_PATH")
    ):
        return (
            f" Homebrew's libraries are in {HOMEBREW_LIB_DIR}: run with "
            f"DYLD_FALLBACK_LIBRARY_PATH={HOMEBREW_LIB_DIR} set."
        )
    return ""


def _warn_minimal_pdf(reason: str, *, hint: str = "") -> None:
    """Say that the PDF about to be returned is the plain fallback, and how to fix it."""
    warnings.warn(
        f"{reason}: returning a minimal plain-text PDF, without layout or styles. "
        "Install the extra (pip install 'hired[pdf]') and its system libraries "
        f"(cairo, pango), or render format='html' and print it.{hint}",
        RuntimeWarning,
        stacklevel=3,
    )


def html_to_pdf(html: str, css: str | None) -> bytes:
    """Convert HTML to PDF using WeasyPrint if available, else minimal builder.

    The fallback warns (``RuntimeWarning``): its output is plain text, not the resume's layout.
    """
    weasyprint = _load_weasyprint()
    if weasyprint is None:
        error = _weasyprint_error
        reason = str(error).split(":")[0] or type(error).__name__
        _warn_minimal_pdf(
            f"WeasyPrint cannot be loaded ({reason})", hint=_homebrew_hint(error)
        )
    else:
        try:  # pragma: no cover (WeasyPrint path typically optional in tests)
            return weasyprint.HTML(string=html).write_pdf(
                stylesheets=[weasyprint.CSS(string=css)] if css else None
            )
        except Exception as error:
            _warn_minimal_pdf(f"WeasyPrint failed ({error!r})")
    text = _extract_text_from_html(html)
    return _build_minimal_pdf(text)


class HTMLRenderer:
    """Renders resume to HTML or PDF.

    Process:
        * Build a sanitized context (omit empty sections).
        * Render via Jinja2 template.
        * If PDF: use WeasyPrint if available, else fallback minimal PDF builder.
    """

    def __init__(self, *, theme_registry: ThemeRegistry | None = None) -> None:
        self._themes = theme_registry or ThemeRegistry()
        self._env = Environment(
            loader=FileSystemLoader(self._themes.themes_path),
            autoescape=select_autoescape(["html", "xml"]),
        )

    # ------------------ Public API ------------------ #
    def render(
        self, content: Any, config: RenderingConfig
    ) -> bytes:  # content is ResumeSchema
        theme = self._themes[config.theme]

        # If a custom_template path is provided, prefer it; otherwise use theme
        html = self._render_to_html(content, theme, config)

        # Choose CSS: prefer custom_css if provided
        css = (
            config.custom_css
            if getattr(config, "custom_css", None)
            else theme.get("css", "")
        )

        if config.format == "pdf":
            return self._html_to_pdf(html, css)
        return _with_css(html, css).encode("utf-8")

    # ------------------ HTML rendering ------------------ #
    def _render_to_html(
        self, content: Any, theme: dict, config: RenderingConfig
    ) -> str:  # content is ResumeSchema
        ctx = self._build_context(content)
        lang = html_lang(getattr(config, "lang", None))
        extra_ids = _extra_section_ids(content)
        labels = section_labels(  # one label set may serve several resumes
            lang, getattr(config, "labels", None), extra_ids=extra_ids, strict=False
        )
        for section in ctx[
            "extra_sections"
        ]:  # an extra section's heading may be renamed
            section["title"] = labels.get(section["id"], section["title"])
        ctx.update(lang=lang, labels=labels)
        ctx["work_sections"] = _work_sections(
            ctx["work"], getattr(config, "work_groups", None)
        )

        # If a custom_template path is provided, and it exists, load it.
        ctpl = getattr(config, "custom_template", None)
        if ctpl:
            # If it's a file path, load its contents and render from string
            if os.path.exists(ctpl):
                with open(ctpl, encoding="utf-8") as f:
                    template_text = f.read()
                template = self._env.from_string(template_text)
                return template.render(**ctx)
            else:
                # Not a file — assume it's a template name in the themes path.
                # Only the lookup may fall back: a template that fails, fails loudly.
                try:
                    template = self._env.get_template(Path(ctpl).as_posix())
                except TemplateNotFound:
                    warnings.warn(
                        f"custom_template {ctpl!r} is neither a file nor a template in "
                        f"the themes path: rendering theme {config.theme!r} instead.",
                        UserWarning,
                        stacklevel=3,
                    )
                else:
                    return template.render(**ctx)

        template = self._env.get_template(theme["template"])
        return template.render(**ctx)

    def _build_context(self, content: Any) -> dict:  # content is ResumeSchema
        # Convert pydantic model to dict, handling the new schema structure
        content_dict = (
            content.model_dump(exclude_none=True)
            if hasattr(content, "model_dump")
            else content
        )

        basics = content_dict.get("basics", {})
        work = content_dict.get("work", [])
        education = content_dict.get("education", [])

        # Core list-valued sections beyond work/education, rendered by name
        # directly in the templates (not folded into extra_sections).
        list_sections = (
            "volunteer",
            "awards",
            "certificates",
            "publications",
            "skills",
            "languages",
            "interests",
            "references",
            "projects",
        )

        # Filter out empty entries from every list-valued core section.
        work = [with_employer_name(w) for w in work if not _is_empty_section(w)]
        education = [e for e in education if not _is_empty_section(e)]
        sections = {
            name: [
                item
                for item in content_dict.get(name, []) or []
                if not _is_empty_section(item)
            ]
            for name in list_sections
        }

        # Handle extra sections (anything not in the core schema)
        extra_sections = list(
            _iter_extra_sections(
                {k: content_dict[k] for k in _extra_section_ids(content_dict)}
            )
        )

        return {
            "basics": basics,
            "work": work,
            "education": education,
            "extra_sections": extra_sections,
            **sections,
        }

    # ------------------ PDF conversion ------------------ #
    def _html_to_pdf(self, html: str, css: str) -> bytes:
        # Delegate to the module-level function (single source of truth).
        return html_to_pdf(html, css)


# ---------------------------- helpers ---------------------------- #


# The end of the head, past any "</head>" written in a comment or a script
_HEAD_END = re.compile(
    r"<!--.*?-->|<script\b.*?</script\s*>|(</head\s*>)", re.IGNORECASE | re.DOTALL
)


def _with_css(html: str, css: str) -> str:
    """``html`` with ``css`` at the end of its head, over the template's own styles.

    Text without a head (a Markdown template, say) is returned as it is.

    >>> _with_css("<head></head><body></body>", "p {color: red}")
    '<head><style>p {color: red}</style></head><body></body>'
    >>> _with_css("# Title", "p {color: red}")
    '# Title'
    """
    ends = (m.start(1) for m in _HEAD_END.finditer(html) if m.group(1))
    at = next(ends, None)
    if not css or at is None:
        return html
    css = css.replace("</", r"<\/")  # "</style" in a comment or string would end it
    return f"{html[:at]}<style>{css}</style>{html[at:]}"


CORE_SECTIONS = frozenset(
    {
        "basics",
        "work",
        "education",
        "volunteer",
        "awards",
        "certificates",
        "publications",
        "skills",
        "languages",
        "interests",
        "references",
        "projects",
        "meta",
        "field_schema",
    }
)


def _extra_section_ids(content: Any) -> list[str]:
    """The names of a resume's sections outside the core schema, empty ones included."""
    if hasattr(content, "model_dump"):
        content = content.model_dump(exclude_none=True)
    return [name for name in content if name not in CORE_SECTIONS]


WORK_GROUP_KEY = "x_group"  # the work entry field naming its group


def _work_sections(
    work: list, work_groups: Mapping[str, str] | None = None
) -> list[dict]:
    """The work entries as headed sections: ``{id, title, entries}``, empty ones dropped.

    Without ``work_groups``, one section whose ``title`` is None (the template's own
    heading). With them, one section per group in the mapping's order, then the
    entries naming no group under the template's own heading.

    >>> sections = _work_sections(
    ...     [{'name': 'A'}, {'name': 'B', 'x_group': 'teaching'}], {'teaching': 'Teaching'}
    ... )
    >>> [(s['id'], s['title'], len(s['entries'])) for s in sections]
    [('work-1', 'Teaching', 1), ('work', None, 1)]
    """
    if not work_groups:
        return [{"id": "work", "title": None, "entries": work}] if work else []
    if not isinstance(work_groups, ABCMapping):
        raise TypeError(
            f"work_groups must map group key to heading; got {work_groups!r}"
        )
    bad = [
        k
        for k, v in work_groups.items()
        if not (isinstance(k, str) and k and isinstance(v, str) and v.strip())
    ]
    if bad:
        raise ValueError(
            f"work_groups needs non-empty string keys and non-blank headings; not so for {bad!r}"
        )
    entries: dict = {key: [] for key in work_groups}
    ungrouped: list = []
    for item in work:
        key = item.get(WORK_GROUP_KEY) if isinstance(item, ABCMapping) else None
        if key is None or key == "":
            ungrouped.append(item)
        elif isinstance(key, str) and key in entries:
            entries[key].append(item)
        else:
            raise ValueError(
                f"Work entry has {WORK_GROUP_KEY}={key!r}, which is not in work_groups: "
                f"{', '.join(map(repr, work_groups))}"
            )
    sections = [
        # numbered, not keyed: a key may hold spaces, which an html id may not
        {"id": f"work-{n}", "title": title, "entries": entries[key]}
        for n, (key, title) in enumerate(work_groups.items(), 1)
    ]
    sections.append({"id": "work", "title": None, "entries": ungrouped})
    return [section for section in sections if section["entries"]]


def _is_empty_section(value: Any) -> bool:
    """Heuristic to determine if a section value is 'empty'."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, tuple, set)):
        return all(_is_empty_section(v) for v in value)
    if isinstance(value, dict):
        return all(_is_empty_section(v) for v in value.values())
    return False


def _html_text(value: Any) -> str:
    """One value of an extra section as escaped inline text.

    >>> _html_text({'title': 'A & B', 'year': 2020, 'note': ''})
    'title: A &amp; B, year: 2020'
    """
    if isinstance(value, Mapping):
        return ", ".join(
            f"{_html_text(k)}: {_html_text(v)}"
            for k, v in value.items()
            if not _is_empty_section(v)
        )
    if isinstance(value, (list, tuple)):
        return ", ".join(_html_text(v) for v in value if not _is_empty_section(v))
    return html_mod.escape(str(value))


def _html_fragment(value: Any) -> str:
    """The HTML for an extra section's value; its text is escaped, never markup."""
    if isinstance(value, (list, tuple)):
        items = [v for v in value if not _is_empty_section(v)]
        return "<ul>" + "".join(f"<li>{_html_text(v)}</li>" for v in items) + "</ul>"
    if isinstance(value, Mapping):
        return (
            "<dl>"
            + "".join(
                f"<dt>{_html_text(k)}</dt><dd>{_html_text(v)}</dd>"
                for k, v in value.items()
                if not _is_empty_section(v)
            )
            + "</dl>"
        )
    return f"<p>{_html_text(value)}</p>"


def _iter_extra_sections(extra: Mapping[str, Any]) -> Iterable[dict]:
    for name, value in extra.items():
        if _is_empty_section(value):
            continue
        section_id = name
        title = name.replace("_", " ").title()
        fragment = _html_fragment(value)
        if not fragment:
            continue
        yield {"id": section_id, "title": title, "html": fragment}


_HIDDEN_TAGS = frozenset({"script", "style", "title"})
_BLOCK_TAGS = frozenset(
    "address article aside blockquote body br dd div dl dt footer h1 h2 h3 h4 h5 h6 "
    "header hr li main nav ol p pre section table tr ul".split()
)


class _VisibleText(HTMLParser):
    """Collects the text a reader would see, with a newline at each block boundary."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._hidden = 0

    def _boundary(self, tag: str) -> None:
        self.parts.append("\n" if tag in _BLOCK_TAGS else " ")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self._hidden += tag in _HIDDEN_TAGS
        self._boundary(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in _HIDDEN_TAGS and self._hidden:
            self._hidden -= 1
        self._boundary(tag)

    def handle_data(self, data: str) -> None:
        if not self._hidden:
            self.parts.append(re.sub(r"\s+", " ", data))


def _extract_text_from_html(html: str) -> str:
    """The visible text of ``html``, one line per block.

    >>> _extract_text_from_html('<style>p {}</style><h1>A &amp; B</h1><p>c <b>d</b></p>')
    'A & B\\nc d'
    """
    parser = _VisibleText()
    parser.feed(html)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).split("\n"))
    return "\n".join(filter(None, lines))


def _build_minimal_pdf(
    text: str, *, line_width: int = 80, lines_per_page: int = 49
) -> bytes:
    """Build a minimal, valid PDF of the given plain text, on as many pages as needed.

    Not layout-aware: each line of ``text`` is wrapped at ``line_width`` characters.
    The font is Helvetica in WinAnsi (cp1252); other characters print as ``?``.
    """
    text = unicodedata.normalize("NFC", text)  # cp1252 has "é", not "e" + an accent
    lines = [
        piece for line in text.split("\n") for piece in textwrap.wrap(line, line_width)
    ] or [""]
    pages = [
        lines[i : i + lines_per_page] for i in range(0, len(lines), lines_per_page)
    ]

    def literal(line: str) -> bytes:
        raw = line.encode("cp1252", errors="replace")
        for char in (b"\\", b"(", b")"):  # the backslash first
            raw = raw.replace(char, b"\\" + char)
        return b"(" + raw + b") Tj"

    def content_stream(page_lines: list[str]) -> bytes:
        # TL sets the leading that T* (next line) moves by
        body = b" T* ".join(map(literal, page_lines))
        stream = b"BT /F1 12 Tf 14 TL 72 734 Td " + body + b" ET"
        return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream)

    # 1 Catalog, 2 Pages, 3 Font, then a (Page, Contents) pair for each page
    page_numbers = range(4, 4 + 2 * len(pages), 2)
    kids = " ".join(f"{n} 0 R" for n in page_numbers)
    bodies = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
    ]
    for number, page_lines in zip(page_numbers, pages):
        bodies.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {number + 1} 0 R >>".encode()
        )
        bodies.append(content_stream(page_lines))

    pdf = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(bodies, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    # xref
    xref_offset = len(pdf)
    count = len(bodies) + 1
    xref_lines = ["xref", f"0 {count}", "0000000000 65535 f "]
    xref_lines += [f"{off:010d} 00000 n " for off in offsets]
    pdf += ("\n".join(xref_lines) + "\n").encode()
    pdf += "trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF".format(
        size=count, start=xref_offset
    ).encode()
    return pdf
