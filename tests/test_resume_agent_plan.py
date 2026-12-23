import sys
import types

import pytest

from hired import resume_agent
from hired.resume_agent import (
    FailedReply,
    Plan,
    PlanStep,
    ResumeExpertAgent,
    ResumeSession,
    LLMConfig,
    SessionState,
)
from datetime import datetime
import pytest
from hired.resume_agent import (
    Plan,
    PlanStep,
    ResumeExpertAgent,
    ResumeSession,
    LLMConfig,
    SessionState,
)
from datetime import datetime


class DummySession(ResumeSession):
    def __init__(self):
        # Minimal init without calling parent heavy init
        self.job_info = "job"
        self.candidate_info = "candidate"
        self.mode = None
        self.llm_config = LLMConfig(model="gpt-3.5-turbo")
        self._memory = None
        self._state = SessionState()
        self._snapshots = []
        self.created_at = datetime.now()
        self.session_id = "dummy"
        self.auto_persist = False
        self._store = None
        self.name = None

    def chat(self, message: str) -> str:
        # Echo back for testing
        return f"RESPOND:{message}"

    def switch_mode(self, mode):
        self.mode = mode


def test_plan_validation_detects_missing_dependency():
    steps = [
        PlanStep(id="s1", action="a", description="d", dependencies=["s2"]),
    ]
    plan = Plan(steps=steps, rationale="r")
    errors = plan.validate()
    assert any("non-existent" in e for e in errors)


def test_plan_validation_detects_cycle():
    steps = [
        PlanStep(id="s1", action="a", description="d", dependencies=["s2"]),
        PlanStep(id="s2", action="b", description="d", dependencies=["s1"]),
    ]
    plan = Plan(steps=steps, rationale="r")
    errors = plan.validate()
    assert any("cycle" in e.lower() for e in errors)


def test_get_executable_steps_and_execution():
    steps = [
        PlanStep(id="s1", action="analyze_job", description="desc1", dependencies=[]),
        PlanStep(
            id="s2", action="generate_draft", description="desc2", dependencies=["s1"]
        ),
    ]
    plan = Plan(steps=steps, rationale="r")
    sess = DummySession()
    agent = ResumeExpertAgent(llm_config=LLMConfig(model="gpt-3.5-turbo"))

    res = agent.execute_plan(sess, plan, interactive=False)
    assert res["success"] is True
    assert set(res["completed_steps"]) == {"s1", "s2"}
    assert "s1" in res["results"] and "s2" in res["results"]
    # Check responses recorded
    assert res["results"]["s1"]["response"].startswith("RESPOND:")


# --------------------------------------------------------------------------- #
# Model calls that fail
# --------------------------------------------------------------------------- #


@pytest.fixture
def replies(monkeypatch, tmp_path):
    """The model's next replies; an exception in the list is raised. No network."""
    queue = []

    def create(**_):
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        message = types.SimpleNamespace(content=reply)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])

    completions = types.SimpleNamespace(create=create)
    client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=completions))
    monkeypatch.setattr(resume_agent, "_mk_openai_client", lambda config: client)
    monkeypatch.setitem(sys.modules, "langchain_openai", None)
    monkeypatch.setenv("HIRED_DATA_DIR", str(tmp_path))
    return queue


@pytest.fixture
def session(replies):
    config = LLMConfig("m", api_key="invented-key")
    return ResumeSession("a job", "a person", llm_config=config, auto_persist=False)


def test_a_failed_call_fails_the_plan(session, replies):
    agent = ResumeExpertAgent()
    replies += ["the needs", RuntimeError("no connection"), "a resume"]
    result = agent.execute_plan(session, agent.propose_plan(session))
    assert result["success"] is False
    assert result["failed_step"] == "step_2"
    assert "expand_achievements" in result["error"]
    assert "no connection" in result["error"]
    assert result["completed_steps"] == list(result["results"]) == ["step_1"]
    assert replies == ["a resume"], "no step after the failed one is tried"


def test_an_error_is_never_the_resume(session, replies):
    replies += ["the needs", "achievements", RuntimeError("no connection")]
    with pytest.raises(RuntimeError, match="generate_draft.*no connection"):
        ResumeExpertAgent().create_resume(session)


def test_no_writing_step_no_resume(session, replies, monkeypatch):
    agent = ResumeExpertAgent()
    plan = Plan([PlanStep("only", "analyze_job", "d")], rationale="r")
    monkeypatch.setattr(agent, "propose_plan", lambda *a, **k: plan)
    replies += ["the needs"]
    with pytest.raises(RuntimeError, match="No resume"):
        agent.create_resume(session)


def test_steps_are_listed_in_the_order_they_were_done(session, replies):
    agent = ResumeExpertAgent()
    replies += [f"reply {i}" for i in range(1, 8)]
    result = agent.execute_plan(
        session, agent.propose_plan(session, mode="comprehensive")
    )
    assert result["success"] is True
    assert result["completed_steps"] == [f"step_{i}" for i in range(1, 8)]
    assert result["resume"] == "reply 7"


def test_a_failed_chat_is_still_text_and_can_be_saved(session, replies, tmp_path):
    replies += [RuntimeError("no connection")]
    reply = session.chat("hello")
    assert isinstance(reply, FailedReply) and reply == "Error: no connection"
    assert [type(turn.content) for turn in session.history] == [str, str]
    session.save(data_dir=tmp_path)
    loaded = ResumeSession.load(session.session_id, data_dir=tmp_path)
    assert loaded.history[-1].content == "Error: no connection"


@pytest.mark.parametrize("empty", [None, "", " \n"])
def test_an_empty_answer_fails_the_plan(session, replies, empty):
    replies += ["the needs", empty]
    agent = ResumeExpertAgent()
    result = agent.execute_plan(session, agent.propose_plan(session))
    assert result["success"] is False and "no answer" in result["error"]


def test_a_session_without_a_state_can_run_a_plan():
    class Chat:
        mode = None

        def chat(self, message):
            return "a resume"

        def switch_mode(self, mode):
            self.mode = mode

    agent = ResumeExpertAgent()
    assert agent.execute_plan(Chat(), agent.propose_plan(None))["resume"] == "a resume"


# Through LangChain, replaced here by a stand-in whose agent does what a test says.


@pytest.fixture
def act(monkeypatch, replies):
    """The agent's moves, one per chat: functions of its tools (by name) that answer."""
    moves = []

    class AgentExecutor:
        def __init__(self, *, tools, **_):
            self.tools = types.SimpleNamespace(**{t.__name__: t for t in tools})

        def invoke(self, context):
            return {"output": moves.pop(0)(self.tools)}

    parts = {
        "langchain_openai": {"ChatOpenAI": lambda **_: types.SimpleNamespace()},
        "langchain": {},
        "langchain.agents": {
            "AgentExecutor": AgentExecutor,
            "create_tool_calling_agent": lambda llm, tools, prompt: None,
        },
        "langchain_core": {},
        "langchain_core.prompts": {
            "ChatPromptTemplate": types.SimpleNamespace(from_messages=list)
        },
        "langchain_core.tools": {"tool": lambda function: function},
    }
    for name, attributes in parts.items():
        module = types.ModuleType(name)
        vars(module).update(attributes)
        monkeypatch.setitem(sys.modules, name, module)
    return moves


def _writes(tools):
    tools.generate_resume_section("resume")
    return "I wrote the resume."


def _says(text):
    return lambda tools: text


WRITING = Plan(
    [
        PlanStep("draft", "generate_draft", "d"),
        PlanStep("refine", "refine", "d", dependencies=["draft"]),
    ],
    rationale="r",
)


def test_the_last_text_written_is_the_resume(session, replies, act):
    agent = ResumeExpertAgent()
    act += [_writes, _says("REFINED")]
    replies += ["DRAFT 1"]
    assert agent.execute_plan(session, WRITING)["resume"] == "REFINED"
    act += [_says("spoken draft"), _writes]
    replies += ["DRAFT 2"]
    assert agent.execute_plan(session, WRITING)["resume"] == "DRAFT 2"


@pytest.mark.parametrize(
    "use",
    [
        lambda tools: tools.generate_resume_section("resume"),
        lambda tools: tools.expand_bullet_point("led a team"),
        lambda tools: tools.distill_text("led a very large team"),
        lambda tools: tools.search_company_info("Acme"),
        lambda tools: tools.find_skill_matches("python", "python"),
    ],
)
def test_a_tool_whose_call_failed_fails_the_step(session, replies, act, use):
    before = session.state.snapshot()
    act += [lambda tools: f"Here it is: {use(tools)}"]
    replies += [RuntimeError("no connection")]
    result = ResumeExpertAgent().execute_plan(session, WRITING)
    assert result["success"] is False and "no connection" in result["error"]
    assert session.state.snapshot() == before


@pytest.mark.parametrize("order", [1, -1])
def test_a_section_that_failed_is_not_made_good_by_another(
    session, replies, act, order
):
    def two_sections(tools):
        sections = ["experience", "skills"]
        return "\n".join(tools.generate_resume_section(name) for name in sections)

    act += [two_sections]
    replies += [RuntimeError("no connection"), "SKILLS"][::order]
    assert isinstance(session.chat("write it"), FailedReply)


@pytest.mark.parametrize("empty", [None, ""])
def test_an_empty_section_does_not_replace_the_draft(session, replies, act, empty):
    act += [_writes, _writes]
    replies += ["DRAFT", empty]
    assert ResumeExpertAgent().execute_plan(session, WRITING)["success"] is False
    assert session.state["drafts"]["resume"] == "DRAFT"


@pytest.mark.parametrize(
    "reply, seen",
    [
        ('```json\n[{"title": "T", "snippet": "S", "url": "U"}]\n```', "**T**\nS"),
        ('[{"title": "T", "snip', '[{"title": "T", "snip'),
        ("They make robots.", "They make robots."),
    ],
)
def test_an_answer_that_is_not_plain_json_is_no_failure(
    session, replies, act, reply, seen
):
    act += [lambda tools: tools.search_company_info("Acme")]
    replies += [reply]
    answer = session.chat("search")
    assert seen in answer and not isinstance(answer, FailedReply)


def test_an_empty_list_is_an_answer(session, replies, act):
    act += [lambda tools: tools.search_company_info("Acme")]
    act += [lambda tools: tools.find_skill_matches("Python", "Rust")]
    replies += ["[]", "[]"]
    assert [session.chat(each) for each in ("search", "match")] == ["Nothing was found."] * 2
    assert session.state["extracted_entities"]["matches"] == []


def test_an_answer_in_blocks_is_left_as_it_is(session, act):
    blocks = [{"type": "text", "text": "hello"}]
    act += [lambda tools: blocks]
    assert session.chat("write it") == blocks


def test_a_tool_that_works_the_second_time_is_no_failure(session, replies, act):
    act += [lambda tools: (_writes(tools), _writes(tools))[1]]
    replies += [RuntimeError("no connection"), "DRAFT"]
    assert session.chat("write it") == "I wrote the resume."
    assert session.state["drafts"]["resume"] == "DRAFT"


@pytest.mark.parametrize("output", [None, "", "Agent stopped due to max iterations."])
def test_an_agent_that_gave_up_fails_the_step(session, act, output):
    act += [_says(output)]
    assert isinstance(session.chat("write it"), FailedReply)
