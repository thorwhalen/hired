"""
High-level orchestration functions - the main API.

These are the primary user-facing functions that coordinate
the entire pipeline.
"""

from typing import Any, TYPE_CHECKING, Union
from collections.abc import Mapping
from pathlib import Path
from hired.base import (
    RenderingConfig,
    ContentSource,
    ResumeSchemaExtended,
)
from hired.content import FileContentSource, DictContentSource, DefaultAIAgent
from hired.util import (
    validate_resume_content_dict,
    ensure_resume_content_dict,
    normalize_and_validate_resume,
)
from hired.labels import DFLT_LANG
from hired.render import _get_renderer_for_format
from hired.config import ConfigStore

if TYPE_CHECKING:
    from hired.search.base import JobResult


def mk_content_for_resume(
    candidate_info_src: Union[ContentSource, str, dict[str, Any]],
    job_info_src: Union[ContentSource, str, dict[str, Any], "JobResult"],
    *,
    agent: Union[Any, None] = None,
    validate: bool = True,
    strict: bool = False,
) -> ResumeSchemaExtended:
    """
    Generate resume content from candidate and job information.

    Args:
        candidate_info_src: Candidate information as ContentSource, file path, or dict
        job_info_src: Job information as ContentSource, file path (JSON, YAML, or the
            text of the posting as .txt or .md), dict, or JobResult
        agent: Optional AI agent for content generation
        validate: Whether to validate the generated content
        strict: Whether to use strict validation

    Returns:
        ResumeSchemaExtended object with generated content

    Examples:
        >>> # Using file paths
        >>> content = mk_content_for_resume("candidate.json", "job.txt")  # doctest: +SKIP
        >>>
        >>> # Using JobResult from job search
        >>> from hired import JobSources, SearchCriteria  # doctest: +SKIP
        >>> sources = JobSources()  # doctest: +SKIP
        >>> jobs = sources.jobspy.search(SearchCriteria(query="python developer"))  # doctest: +SKIP
        >>> content = mk_content_for_resume(candidate_dict, jobs[0])  # doctest: +SKIP
    """

    job_text_key = "job_description"

    def _to_source(src, *, text_key=None):
        # Check if it's a JobResult
        if hasattr(src, "title") and hasattr(src, "source"):
            # It's a JobResult, convert to text
            from hired.job_utils import job_to_text

            job_text = job_to_text(src)
            return DictContentSource({job_text_key: job_text})
        elif isinstance(src, dict):
            return DictContentSource(src)
        elif isinstance(src, str):
            return FileContentSource(src, text_key=text_key)
        return src

    candidate = _to_source(candidate_info_src).read()
    job = _to_source(job_info_src, text_key=job_text_key).read()
    agent = agent or DefaultAIAgent()
    content = agent.generate_content(candidate, job)
    if validate:
        content_dict = (
            content.model_dump() if hasattr(content, "model_dump") else content
        )
        assert validate_resume_content_dict(content_dict), "Validation failed"
    return content


def mk_resume(
    content: Union[ResumeSchemaExtended, dict[str, Any]],
    rendering: Union[RenderingConfig, dict[str, Any], None] = None,
    *,
    output_path: Union[str, None] = None,
    strict: bool = False,
    tailored_for: Union[str, None] = None,
    write_manifest: bool = True,
) -> bytes:
    """
    Render resume content to final format.

    With ``output_path`` the document is written there, and (unless ``write_manifest`` is
    False) a ``<output_path>.manifest.json`` next to it records its sha256, when it was
    built, what it was ``tailored_for`` and the template and inputs it came from
    (see :mod:`hired.manifest`).
    """
    # Normalize and validate in a single place. Accept dicts or pydantic models.
    if isinstance(content, dict):
        content = normalize_and_validate_resume(content, strict=strict)
    elif hasattr(content, "model_dump"):
        # Convert to dict and re-normalize; this will validate and prune None
        content_dict = content.model_dump()
        content = normalize_and_validate_resume(content_dict, strict=strict)

    if rendering is None:
        rendering = RenderingConfig()
    elif isinstance(rendering, dict):
        rendering = RenderingConfig(**rendering)
    renderer = _get_renderer_for_format(rendering.format)
    result = renderer.render(content, rendering)
    if output_path:
        with open(output_path, "wb") as f:
            f.write(result)
        if write_manifest:
            _write_render_manifest(output_path, content, rendering, tailored_for)
    return result


def _write_render_manifest(output_path, content, rendering, tailored_for) -> None:
    """Write the manifest beside a rendered document; a failure warns and never loses the render."""
    import dataclasses
    import warnings

    from hired.manifest import write_manifest

    settings = {
        f.name: getattr(rendering, f.name) for f in dataclasses.fields(rendering)
    }
    if settings.get("labels") is not None:
        settings["labels"] = dict(settings["labels"])
    groups = settings.pop("work_groups", None)  # absent, so older manifests still match
    if groups:  # pairs: their order is the print order, which a hashed dict loses
        settings["work_groups"] = [list(pair) for pair in dict(groups).items()]
    template = rendering.theme
    custom = rendering.custom_template
    if custom:
        template = Path(custom).name
        if Path(custom).is_file():  # the template's text, not its (machine-bound) path
            settings["custom_template"] = Path(custom).read_text(encoding="utf-8")
    inputs = {
        "content": content.model_dump() if hasattr(content, "model_dump") else content,
        "rendering": settings,
    }
    try:
        write_manifest(
            output_path, inputs=inputs, template=template, tailored_for=tailored_for
        )
    except Exception as error:  # whatever fails, the document is already written
        warnings.warn(f"The document was written, but not its manifest: {error}")


def render_resume_with_template_and_css(
    content: Union[ResumeSchemaExtended, dict[str, Any]],
    template_path: Union[str, Path],
    css_path: Union[str, Path, None] = None,
    *,
    format: str = "pdf",
    strict: bool = False,
    lang: str = DFLT_LANG,
    labels: Union[Mapping[str, str], None] = None,
    work_groups: Union[Mapping[str, str], None] = None,
) -> bytes:
    """Render a resume dict (or pydantic model) to PDF using a specific
    HTML template file and optional CSS file.

    Args:
        content: Resume content as a dict or ResumeSchemaExtended instance.
        template_path: Path to an HTML/Jinja template file to render from.
        css_path: Optional path to a CSS file; its contents will be passed to
            the renderer as `custom_css` so PDF rendering picks up the styles.
        format: Output format, 'pdf' or 'html'. Default is 'pdf'.
        strict: If True, enable stricter schema validation.
        lang: Language tag for ``{{ lang }}`` and the ``{{ labels.x }}`` headings.
        labels: Section id -> heading, over the packaged set for ``lang``.
        work_groups: Group key -> heading (see ``RenderingConfig.work_groups``).

    Returns:
        PDF file bytes.
    """
    from pathlib import Path

    # Normalize input content (mk_resume will also normalize, but do it here
    # to provide clearer error messages earlier).
    content = ensure_resume_content_dict(content)
    content = normalize_and_validate_resume(content, strict=strict)

    tpl_path = Path(template_path)
    if not tpl_path.exists():
        raise FileNotFoundError(f"Template file not found: {tpl_path}")

    css_text = None
    if css_path is not None:
        css_path = Path(css_path)
        if not css_path.exists():
            raise FileNotFoundError(f"CSS file not found: {css_path}")
        css_text = css_path.read_text(encoding="utf-8")

    rendering = RenderingConfig(
        format=format,
        theme="default",
        custom_template=str(tpl_path),
        custom_css=css_text,
        lang=lang,
        labels=labels,
        work_groups=work_groups,
    )

    return mk_resume(content, rendering, strict=strict)
