"""Section headings for rendered resumes, one packaged set per language.

``section_labels(lang, overrides)`` gives the mapping a template reads as
``{{ labels.work }}``: the packaged set for ``lang`` (its primary subtag, so ``fr-CA`` is
``fr``), overlaid by the caller's own headings (a language with no packaged set needs
them; English fills any gap). Ids are the JSON Resume section names plus
``resume`` (the page title), ``present`` (the end date of an ongoing position) and ``experience`` (the minimal theme's name for ``work``: override both to rename it everywhere). A language with no packaged set raises, naming the available
ones, rather than silently rendering English.
"""

from __future__ import annotations

import warnings
from collections.abc import Iterable, Mapping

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
        "present": "Present",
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
        "present": "Présent",
    },
}


def html_lang(lang: str | None) -> str:
    """A language tag as ``<html lang>`` wants it: ``' fr_CA'`` -> ``'fr-CA'``, empty or None -> ``'en'``."""
    parts = (lang or "").strip().replace("_", "-").split("-")
    if not parts[0]:
        return DFLT_LANG
    return "-".join([parts[0].lower(), *parts[1:]])


def primary_subtag(lang: str | None) -> str:
    """``'fr-CA'`` -> ``'fr'``; the language a label set is keyed by."""
    return html_lang(lang).split("-")[0]


def section_labels(
    lang: str = DFLT_LANG,
    overrides: Mapping[str, str] | None = None,
    *,
    extra_ids: Iterable[str] = (),
    strict: bool = True,
) -> dict[str, str]:
    """The headings for ``lang``, with ``overrides`` (section id -> heading) on top.

    ``extra_ids`` are the ids of the resume's own extra sections, which may be renamed too.
    Any other id raises, or with ``strict=False`` (rendering a resume, which need not have
    every section a reused label set names) only warns.
    """
    unknown = set(overrides or {}) - set(LABELS[DFLT_LANG]) - set(extra_ids)
    if unknown:
        message = (
            f"Unknown section ids in labels: {sorted(unknown)}; "
            f"known: {', '.join(LABELS[DFLT_LANG])}"
        )
        if strict:
            raise ValueError(message)
        warnings.warn(f"{message}. Unused by this resume.", UserWarning, stacklevel=3)
    base = LABELS.get(primary_subtag(lang))
    if base is None:
        if not overrides:
            raise ValueError(
                f"No packaged section headings for lang={lang!r}; available: "
                f"{', '.join(sorted(LABELS))}. Pass labels={{...}} to give your own."
            )
        base = LABELS[DFLT_LANG]  # the caller's headings win; English fills any gap
    bad = [k for k, v in (overrides or {}).items() if not isinstance(v, str)]
    if bad:
        raise ValueError(f"Section headings must be strings; not so for {sorted(bad)}")
    return {**base, **(overrides or {})}
