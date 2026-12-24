"""RenderCV renderer implementation using the RenderCV backend."""

import importlib.util
import re
import tempfile
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Any
from hired.base import Renderer, RenderingConfig
from hired.labels import DFLT_LANG, primary_subtag
from hired.renderers.html import _is_empty_section
from hired.util import normalize_and_validate_resume, with_employer_name
from pydantic_core import to_jsonable_python

# Availability is probed without importing: ``import hired`` must not load the
# ``rendercv`` extra (see tests/test_import_safety.py).
RENDERCV_AVAILABLE = all(
    importlib.util.find_spec(name) is not None
    for name in ("rendercv", "jsonresume_to_rendercv")
)


@lru_cache(maxsize=1)
def _load_rendercv() -> tuple:
    """Import the ``rendercv`` extra on first use; returns ``(converter_class, rendercv_api)``.

    Raises ``ImportError`` with install instructions if the extra is unusable.
    """
    try:
        from jsonresume_to_rendercv.converter import JSONResumeConverter
        from rendercv import api as rendercv_api
    except ImportError as e:
        raise ImportError(
            "RenderCV renderer requires 'rendercv' and 'jsonresume-to-rendercv' packages. "
            "Install with: pip install hired[rendercv]"
        ) from e
    return JSONResumeConverter, rendercv_api


def _warn_if_localisation_ignored(config: RenderingConfig) -> None:
    """Say so when ``lang``/``labels``/``work_groups`` are set: it writes its own headings."""
    if primary_subtag(config.lang) != DFLT_LANG or config.labels or config.work_groups:
        warnings.warn(
            "The RenderCV renderer ignores `lang`, `labels` and `work_groups`: its headings are not "
            "localised or grouped. Use format='pdf' or 'html' for them.",
            UserWarning,
            stacklevel=3,
        )


# The fields each part of a resume should have; ``strict_validation`` insists on them.
_EXPECTED = {
    "basics": ("name", "email", "phone", "summary", "url"),
    "work": ("name", "position", "startDate"),
    "education": ("institution", "area", "studyType", "startDate", "endDate"),
    "publications": ("name", "publisher", "releaseDate", "url"),
    "projects": ("name", "description", "startDate", "endDate"),
    "skills": ("name",),
    "awards": ("title", "date", "awarder"),
}
# Of these, the ones that cannot be left out: a resume needs a name, and RenderCV's own
# models require the others.
_DEMANDED = {
    "basics": ("name",),
    "work": ("name", "position"),
    "education": ("institution", "area"),
    "publications": ("name",),
    "projects": ("name",),
    "awards": ("title", "awarder"),
}

# The networks RenderCV has, by their name in lower case without spaces or marks.
_NETWORKS = {
    re.sub(r"\W", "", name.lower()): name
    for name in (
        "LinkedIn",
        "GitHub",
        "GitLab",
        "Instagram",
        "ORCID",
        "Mastodon",
        "StackOverflow",
        "ResearchGate",
        "YouTube",
        "Google Scholar",
        "Telegram",
        "X",
    )
} | {"twitter": "X"}
# Sections of the JSON Resume schema passed on as they are
_OTHER_SECTIONS = ("volunteer", "certificates", "languages", "interests", "references")


def _without_blanks(value: Any) -> Any:
    """``value`` without the blank texts and the None it holds, at any depth.

    >>> _without_blanks({"a": " ", "b": ["x", "", None], "c": [{"d": ""}], "e": 0})
    {'b': ['x'], 'c': [{}], 'e': 0}
    """

    def is_blank(v: Any) -> bool:
        return v is None or (isinstance(v, str) and not v.strip())

    if isinstance(value, dict):
        return {k: _without_blanks(v) for k, v in value.items() if not is_blank(v)}
    if isinstance(value, list):
        return [_without_blanks(v) for v in value if not is_blank(v)]
    return value


def _entry_dates(entry: dict, *, may_be_ongoing: bool) -> dict:
    """The dates of ``entry`` as RenderCV writes them, only those it has.

    RenderCV reads a start alone as "to the present", so a single date goes in ``date``
    unless the entry may be ongoing.

    >>> _entry_dates({"startDate": "2020"}, may_be_ongoing=True)
    {'start_date': '2020', 'end_date': 'present'}
    >>> _entry_dates({"startDate": "2020"}, may_be_ongoing=False)
    {'date': '2020'}
    >>> _entry_dates({"endDate": "2021"}, may_be_ongoing=True)
    {'date': '2021'}
    """
    start, end = entry.get("startDate"), entry.get("endDate")
    if start and (end or may_be_ongoing):
        return {"start_date": start, "end_date": end or "present"}
    return {"date": start or end} if start or end else {}


class RenderCVRenderer(Renderer):
    """Renderer that uses RenderCV for high-quality PDF generation.

    This renderer:
    1. Converts JSON Resume format to RenderCV YAML format
    2. Uses RenderCV to generate PDF with LaTeX/Typst backend
    3. Returns the rendered PDF bytes

    It puts nothing in place of a missing field: the field is left out, with a warning.
    These cannot be left out, and ``render`` raises a ``ValueError`` naming the missing
    ones: the name of the person; the employer and position of a job; the institution and
    area of a study; the name of a publication or project; the title and awarder of an
    award.
    """

    def __init__(self, strict_validation: bool = False) -> None:
        """Initialize RenderCV renderer.

        Args:
            strict_validation: If True, raise a ``ValueError`` when any expected field is
                missing. If False (default), leave missing fields out and warn, and
                raise only for those that cannot be left out.
        """
        if not RENDERCV_AVAILABLE:
            raise ImportError(
                "RenderCV renderer requires 'rendercv' and 'jsonresume-to-rendercv' packages. "
                "Install with: pip install hired[rendercv]"
            )
        self.strict_validation: bool = strict_validation
        self.warnings: list[str] = []

    def render(
        self, content: Any, config: RenderingConfig
    ) -> bytes:  # content is ResumeSchemaExtended
        """Render resume content using RenderCV backend."""
        self.warnings = []  # Reset warnings for each render
        _warn_if_localisation_ignored(config)
        converter_class, rendercv_api = _load_rendercv()

        json_resume = self._content_to_json_resume_robust(content)
        yaml_content = self._to_rendercv_yaml(json_resume, converter_class)

        # Print warnings if any
        if self.warnings:
            print("⚠️  RenderCV Data Warnings:")
            for warning in self.warnings:
                print(f"   • {warning}")
            print()

        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "resume.pdf"
            try:
                # It returns the validation errors it finds, and raises for the rest
                errors = rendercv_api.create_a_pdf_from_a_yaml_string(
                    yaml_file_as_string=yaml_content, output_file_path=pdf_path
                )
            except Exception as e:
                # Debug: show YAML content and detailed error
                print(f"RenderCV PDF generation failed: {e}")
                print(f"YAML content preview:")
                print(
                    yaml_content[:500] + "..."
                    if len(yaml_content) > 500
                    else yaml_content
                )
                raise RuntimeError(f"RenderCV PDF generation failed: {e}")

            # Read and return PDF bytes
            if pdf_path.exists():
                pdf = pdf_path.read_bytes()
                if not pdf.startswith(b"%PDF"):  # rendercv 2.2 writes Typst source here
                    raise RuntimeError(
                        "The installed rendercv did not write a PDF: "
                        "try another version, such as rendercv[full]==2.3"
                    )
                return pdf
            details = "; ".join(
                f"{'.'.join(map(str, error['loc']))}: {error['msg']}"
                for error in errors or []
            )
            raise RuntimeError(
                "RenderCV failed to generate PDF: "
                + (details or "no output file created")
            )

    def _to_rendercv_yaml(self, json_resume: dict, converter_class: type) -> str:
        """The RenderCV input for ``json_resume``, without the fields it lacks."""
        basics = json_resume["basics"]
        # The converter wants whole locations and few networks: both are written below
        converter = converter_class(
            {**json_resume, "basics": {**basics, "location": None, "profiles": []}}
        )
        cv = _without_blanks(converter.render_cv["cv"])
        cv["social_networks"] = self._social_networks(basics.get("profiles") or [])

        location = basics.get("location") or {}
        cv["location"] = ", ".join(
            location[key] for key in ("city", "countryCode") if location.get(key)
        )
        if not cv["location"]:
            del cv["location"]
            self.warnings.append("basics: no city or country, location left out")

        sections = cv["sections"]
        for section, source, may_be_ongoing in (
            ("experience", "work", True),
            ("education", "education", False),
            ("projects", "projects", False),
        ):
            for written, entry in zip(sections.get(section, []), json_resume[source]):
                for key in ("start_date", "end_date", "date"):
                    written.pop(key, None)
                written.update(_entry_dates(entry, may_be_ongoing=may_be_ongoing))
        sections["technologies"] = [
            line for line in sections.get("technologies", []) if line.get("details")
        ]
        cv["sections"] = {name: lines for name, lines in sections.items() if lines}

        converter.render_cv = {"cv": cv}
        return converter.convert()

    def _social_networks(self, profiles: list[dict]) -> list[dict]:
        """The profiles as RenderCV writes them, those it cannot show left out."""
        shown = []
        for profile in profiles:
            network, username = profile.get("network", ""), profile.get("username")
            name = _NETWORKS.get(re.sub(r"[\W_]", "", network.lower()))
            if name and username:
                shown.append({"network": name, "username": username})
            else:
                why = "no username" if name else "not a network RenderCV shows"
                self.warnings.append(f"Profile {network!r} left out: {why}")
        return shown

    def _content_to_json_resume_robust(
        self, content: Any
    ) -> dict:  # content is ResumeSchemaExtended
        """``content`` as a JSON Resume dict, with "" for each expected field it lacks.

        Raises ``ValueError`` for the missing fields that cannot be left out, and for
        values of the wrong type.
        """
        if not hasattr(content, "model_dump"):
            plain = _without_blanks(to_jsonable_python(content))  # dates -> strings
            content = normalize_and_validate_resume(plain, strict=False)
        content_dict = _without_blanks(
            content.model_dump(mode="json", exclude_none=True)
        )
        demanded = _EXPECTED if self.strict_validation else _DEMANDED
        refused: list[str] = []

        def checked(section: str, entry: dict, label: str) -> dict:
            missing = [f for f in _EXPECTED[section] if _is_empty_section(entry.get(f))]
            for field in missing:
                if field in demanded.get(section, ()):
                    refused.append(f"{label}: {field}")
                else:
                    self.warnings.append(f"{label}: no {field}, left out")
            return {**entry, **dict.fromkeys(missing, "")}

        json_resume = {
            "basics": checked("basics", content_dict.get("basics") or {}, "basics")
        }
        # Sections RenderCV shows, then the other ones of the JSON Resume schema
        for section in [*_EXPECTED, *_OTHER_SECTIONS]:
            if section == "basics":
                continue
            entries = content_dict.get(section) or []
            if section in _EXPECTED:
                entries = [
                    checked(section, with_employer_name(entry), f"{section} entry {i}")
                    for i, entry in enumerate(entries, 1)
                    if self.strict_validation or not _is_empty_section(entry)
                ]
            json_resume[section] = entries
        json_resume["skills"] = [
            {**skill, "keywords": skill.get("keywords") or []}
            for skill in json_resume["skills"]
        ]

        # Handle any extra sections (not in standard JSON Resume schema)
        for section, data in content_dict.items():
            if section not in {*json_resume, "field_schema", "meta"}:
                json_resume[section] = data
                self.warnings.append(
                    f"Unknown section '{section}' may not render correctly"
                )

        if refused:
            raise ValueError(
                "The resume lacks fields the RenderCV renderer needs: "
                f"{'; '.join(refused)}. Fill them in, or use another format "
                "('pdf' or 'html'), which leaves missing fields out."
            )
        return json_resume

    def _content_to_json_resume(
        self, content: Any
    ) -> dict:  # content is ResumeSchemaExtended
        """Legacy method - kept for backward compatibility."""
        return self._content_to_json_resume_robust(content)
