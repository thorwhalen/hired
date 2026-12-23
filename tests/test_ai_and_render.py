"""CI-safe tests for the AI agent seam and HTML->PDF rendering.

All tests run with only core dependencies and no secrets/network: the LLM is a
mock client and the PDF path is exercised via the no-WeasyPrint fallback.
"""

import json

import hired
from hired import mk_content_for_resume, DefaultAIAgent, LLMResumeAgent
from hired.renderers import html as html_mod


MINIMAL_CANDIDATE = {"basics": {"name": "John Doe", "email": "john@example.com"}}
JOB = {"job_description": "Senior Python Developer at TechCorp"}


def test_mk_content_uses_default_agent():
    content = mk_content_for_resume(MINIMAL_CANDIDATE, JOB)
    assert content.basics.name == "John Doe"


def test_mk_content_dependency_injection_seam():
    """A custom agent is used verbatim (the DI seam)."""

    class RecordingAgent:
        def __init__(self):
            self.calls = []

        def generate_content(self, candidate, job):
            self.calls.append((candidate, job))
            return hired.ResumeSchemaExtended(**candidate)

    agent = RecordingAgent()
    mk_content_for_resume(MINIMAL_CANDIDATE, JOB, agent=agent)
    assert len(agent.calls) == 1


def test_llm_resume_agent_with_injected_client_no_network():
    """LLMResumeAgent works with an injected fake client — no openai, no network."""

    tailored = {"basics": {"name": "John Doe", "email": "john@example.com",
                           "label": "Senior Python Developer"}}

    class _Msg:
        content = json.dumps(tailored)

    class _Choice:
        message = _Msg()

    class _Resp:
        choices = [_Choice()]

    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    assert kwargs["response_format"] == {"type": "json_object"}
                    return _Resp()

    agent = LLMResumeAgent(client=FakeClient())
    content = agent.generate_content(MINIMAL_CANDIDATE, JOB)
    assert content.basics.label == "Senior Python Developer"


import pytest


def test_html_to_pdf_fallback_without_weasyprint(monkeypatch):
    """The minimal-PDF fallback produces valid PDF bytes when WeasyPrint is absent."""
    monkeypatch.setattr(html_mod, "_load_weasyprint", lambda: None)
    with pytest.warns(RuntimeWarning, match="minimal plain-text"):
        pdf = html_mod.html_to_pdf("<html><body>Hello</body></html>", None)
    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF")


def test_default_and_llm_agents_share_protocol():
    # Both implement generate_content(candidate, job) -> ResumeSchemaExtended.
    assert hasattr(DefaultAIAgent(), "generate_content")
    assert hasattr(LLMResumeAgent(), "generate_content")


class _RecordsTheJob:
    def generate_content(self, candidate_info, job_info):
        self.job = dict(job_info)
        return hired.ResumeSchemaExtended(**candidate_info)


@pytest.mark.parametrize("name", ["job.txt", "job.MD"])
def test_the_job_can_be_a_text_file(tmp_path, name):
    """The README's first example: ``mk_content_for_resume("candidate.json", "job.txt")``."""
    candidate = tmp_path / "candidate.json"
    candidate.write_text(json.dumps(MINIMAL_CANDIDATE), encoding="utf-8")
    job = tmp_path / name
    job.write_text("D\u00e9veloppeur Python, 5 years", encoding="utf-8")
    agent = _RecordsTheJob()
    content = mk_content_for_resume(str(candidate), str(job), agent=agent)
    assert agent.job == {"job_description": "D\u00e9veloppeur Python, 5 years"}
    assert content.basics.name == MINIMAL_CANDIDATE["basics"]["name"]


def test_a_text_file_is_still_refused_as_the_candidate(tmp_path):
    cv = tmp_path / "cv.txt"
    cv.write_text("Jane Doe")
    with pytest.raises(ValueError, match="Unsupported file type"):
        mk_content_for_resume(str(cv), JOB)


@pytest.mark.parametrize("content", ["Café".encode("cp1252"), b" \n", None])
def test_a_job_file_without_readable_text_is_named(tmp_path, content):
    from hired.content import FileContentSource

    path = tmp_path / "job.txt"
    if content is not None:
        path.write_bytes(content)
    with pytest.raises(ValueError, match="job.txt"):
        FileContentSource(str(path), text_key="job_description").read()
