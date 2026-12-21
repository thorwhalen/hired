"""Section headings for rendered resumes, one packaged set per language.

``section_labels(lang, overrides)`` gives the mapping a template reads as
``{{ labels.work }}``: the packaged set for ``lang`` (its primary subtag, so ``fr-CA`` is
``fr``), overlaid by the caller's own headings. Ids are the JSON Resume section names plus
``resume`` (the page title). A language with no packaged set raises, naming the available
ones, rather than silently rendering English.
"""

from __future__ import annotations

from collections.abc import Mapping

DFLT_LANG = "en"

LABELS: dict[str, dict[str, str]] = {
    "en": {
        "resume": "Resume",
        "work": "Work",
        "experience": "Experience",
        "education": "Education",
        "skills": "Skills",
        "projects": "Projects",
        "publications": "Publications",
        "languages": "Languages",
        "awards": "Awards",
        "certificates": "Certificates",
        "volunteer": "Volunteer",
        "interests": "Interests",
        "references": "References",
    },
    "fr": {
        "resume": "CV",
        "work": "Expérience professionnelle",
        "experience": "Expérience",
        "education": "Formation",
        "skills": "Compétences",
        "projects": "Projets",
        "publications": "Publications",
        "languages": "Langues",
        "awards": "Distinctions",
        "certificates": "Certifications",
        "volunteer": "Bénévolat",
        "interests": "Centres d'intérêt",
        "references": "Références",
    },
}


def primary_subtag(lang: str) -> str:
    """``'fr-CA'`` -> ``'fr'``; the language a label set is keyed by."""
    return (lang or DFLT_LANG).replace("_", "-").split("-")[0].lower()


def section_labels(
    lang: str = DFLT_LANG, overrides: Mapping[str, str] | None = None
) -> dict[str, str]:
    """The headings for ``lang``, with ``overrides`` (section id -> heading) on top."""
    key = primary_subtag(lang)
    if key not in LABELS:
        raise ValueError(
            f"No packaged section headings for lang={lang!r}; available: "
            f"{', '.join(sorted(LABELS))}. Pass labels={{...}} to give your own."
        )
    return {**LABELS[key], **(overrides or {})}
