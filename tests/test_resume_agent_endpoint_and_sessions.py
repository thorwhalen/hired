"""Where the resume agent sends its model calls, and what a saved session holds.

No network and no real key: ``openai`` is replaced by a recorder, and LangChain is
hidden so that a chat takes the direct path. All data here is invented.
"""

import json
import os
import pickle
import stat
import sys
import threading
import types
from dataclasses import dataclass, field

import pytest

from hired import resume_agent
from hired.resume_agent import (
    DistillationAgent,
    ExpansionAgent,
    LLMConfig,
    MatchingAgent,
    ModelRegistry,
    ResumeSession,
    SearchAgent,
    SessionStore,
)

FAKE_KEY = "invented-key-0123456789"
WORKERS = [ExpansionAgent, DistillationAgent, MatchingAgent, SearchAgent]


@pytest.fixture
def clients(monkeypatch):
    """The keyword arguments of every OpenAI client that gets built."""
    built = []

    class FakeOpenAI:
        def __init__(self, **kwargs):
            built.append(kwargs)
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(create=self._create)
            )

        @staticmethod
        def _create(**_):
            message = types.SimpleNamespace(content="[]")
            return types.SimpleNamespace(
                choices=[types.SimpleNamespace(message=message)]
            )

    fake_openai = types.ModuleType("openai")
    fake_openai.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_openai)
    monkeypatch.setitem(sys.modules, "langchain_openai", None)
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TOGETHER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return built


@pytest.fixture(autouse=True)
def data_root(monkeypatch, tmp_path):
    """A private data root, and an old session folder that does not exist yet."""
    root = tmp_path / "data"
    monkeypatch.setenv("HIRED_DATA_DIR", str(root))
    monkeypatch.setattr(
        resume_agent, "LEGACY_SESSION_DATA_PATH", tmp_path / "old_sessions"
    )
    return root


def _session(config, **kwargs):
    return ResumeSession("a job", "a candidate", llm_config=config, **kwargs)


def _use_worker(worker):
    if isinstance(worker, ExpansionAgent):
        worker.expand("text", {})
    elif isinstance(worker, DistillationAgent):
        worker.distill("text")
    elif isinstance(worker, MatchingAgent):
        list(worker.find_matches("candidate", "job"))
    else:
        list(worker.search("query"))


# --------------------------------------------------------------------------- #
# Endpoint
# --------------------------------------------------------------------------- #


def test_every_call_goes_to_the_configured_server(clients):
    config = LLMConfig("m", api_key=FAKE_KEY, base_url="https://llm.example/v1")
    session = _session(config, auto_persist=False)
    session.chat("hello")
    session._generate_with_llm("a prompt")
    for worker in WORKERS:
        _use_worker(worker(llm_config=config))

    assert len(clients) == 2 + len(WORKERS)
    for kwargs in clients:
        assert kwargs == {"api_key": FAKE_KEY, "base_url": "https://llm.example/v1"}


def test_openai_defaults_are_left_to_the_client(clients):
    _session(LLMConfig("m"), auto_persist=False).chat("hello")
    assert clients == [{"api_key": None, "base_url": None}]


@pytest.mark.parametrize(
    "given, expected",
    [
        (None, "http://localhost:11434/v1"),
        ("http://localhost:11434", "http://localhost:11434/v1"),
        ("http://box.example:11434/", "http://box.example:11434/v1"),
        ("http://box.example/custom", "http://box.example/custom"),
    ],
)
def test_ollama_address(clients, given, expected):
    config = LLMConfig("m", provider="ollama", base_url=given)
    _session(config, auto_persist=False).chat("hello")
    assert clients[0]["base_url"] == expected


def test_another_provider_never_gets_the_openai_key(clients, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "invented-openai-key")
    monkeypatch.setenv("TOGETHER_API_KEY", "invented-together-key")
    for config in (
        LLMConfig("m", provider="ollama"),
        LLMConfig("m", provider="Together"),
        LLMConfig("m", provider="my-own", base_url="https://llm.example/v1"),
    ):
        _session(config, auto_persist=False).chat("hello")

    local, together, own = clients
    assert local["api_key"] and local["api_key"] != "invented-openai-key"
    assert together["api_key"] == "invented-together-key"
    assert "together" in together["base_url"]
    assert own["api_key"] and own["api_key"] != "invented-openai-key"


KEY_VARIABLES = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "together": "TOGETHER_API_KEY",
}


@pytest.fixture
def keys_in_the_environment(clients, monkeypatch):
    for variable in KEY_VARIABLES.values():
        monkeypatch.setenv(variable, f"invented-{variable}")


@pytest.mark.parametrize("provider", KEY_VARIABLES)
@pytest.mark.parametrize(
    "address, variable",
    [
        ("https://llm.example/v1", None),
        ("https://api.openai.com/v1", "OPENAI_API_KEY"),
        ("https://eu.API.openai.com:443/v1", "OPENAI_API_KEY"),
        ("https://api.anthropic.com/v1/", "ANTHROPIC_API_KEY"),
        ("https://api.together.xyz/v1", "TOGETHER_API_KEY"),
        ("https://api.openai.com.llm.example/v1", None),
        ("https://evilapi.openai.com/v1", None),
        ("https://other.openai.com/v1", None),
        ("https://api.openai.com@llm.example/v1", None),
        ("http://api.openai.com/v1", None),
    ],
)
def test_the_address_decides_the_key(
    keys_in_the_environment, provider, address, variable
):
    kwargs = LLMConfig("m", provider=provider, base_url=address).client_kwargs()
    expected = f"invented-{variable}" if variable else resume_agent._NO_KEY
    assert kwargs == {"api_key": expected, "base_url": address}


@pytest.mark.parametrize("provider", KEY_VARIABLES)
@pytest.mark.parametrize("in_extra", [False, True])
def test_a_session_loaded_without_its_key_uses_no_other(
    keys_in_the_environment, clients, provider, in_extra
):
    address = "https://llm.example/v1"
    where = {"extra_params": {"base_url": address}} if in_extra else {}
    config = LLMConfig(
        "m", provider=provider, api_key=FAKE_KEY, **(where or {"base_url": address})
    )
    session = _session(config)
    session.save()
    ResumeSession.load(session.session_id).chat("hello")
    assert clients == [{"api_key": resume_agent._NO_KEY, "base_url": address}]


@pytest.mark.parametrize("address", ["http://[::1/v1", "llm.example/v1", "file:///x", " \n"])
def test_a_blank_address_in_extra_params_is_refused(clients, address):
    config = LLMConfig("m", api_key=FAKE_KEY, base_url="https://llm.example/v1")
    config.extra_params["base_url"] = address
    with pytest.raises(ValueError, match="base_url"):
        config.client_kwargs()


@pytest.mark.parametrize("address", ["http://[::1/v1", "llm.example/v1", "file:///x", " "])
def test_what_is_no_address_is_refused_also_once_saved(clients, address):
    session = _session(LLMConfig("m", base_url=address))
    session.save()
    for each in (session, ResumeSession.load(session.session_id)):
        with pytest.raises(ValueError, match="base_url"):
            each.chat("hello")
    assert clients == []


@pytest.mark.parametrize(
    "provider, variable, host",
    [
        ("anthropic", "ANTHROPIC_API_KEY", "api.anthropic.com"),
        ("together", "TOGETHER_API_KEY", "api.together.xyz"),
    ],
)
@pytest.mark.parametrize("empty", [False, True])
def test_a_known_provider_needs_its_key(
    clients, monkeypatch, provider, variable, host, empty
):
    if empty:
        monkeypatch.setenv(variable, "")
    config = LLMConfig("m", provider=provider)
    session = _session(config, auto_persist=False)
    for call in (
        lambda: session.chat("hello"),
        lambda: session._generate_with_llm("a prompt"),
        lambda: ExpansionAgent(llm_config=config).expand("text", {}),
    ):
        with pytest.raises(ValueError, match=variable):
            call()
    assert clients == [] and session.history == []

    monkeypatch.setenv(variable, FAKE_KEY)
    session.chat("hello")
    assert clients[0]["api_key"] == FAKE_KEY and host in clients[0]["base_url"]
    assert len(session.history) == 2


def test_each_role_of_a_registry_has_its_server(clients):
    registry = ModelRegistry(
        supervisor=LLMConfig("big", base_url="https://big.example/v1"),
        workers=LLMConfig("small", base_url="https://small.example/v1"),
        matching=LLMConfig("other", base_url="https://other.example/v1"),
    )
    session = ResumeSession("j", "c", model_registry=registry, auto_persist=False)
    session.chat("hello")
    session._expansion_agent.expand("text", {})
    list(session._matching_agent.find_matches("candidate", "job"))
    hosts = [c["base_url"].split("//")[1].split(".")[0] for c in clients]
    assert hosts == ["big", "small", "other"]


def test_openai_account_settings_stay_with_openai(clients, monkeypatch):
    openai = sys.modules["openai"]
    openai.OpenAI.organization = openai.OpenAI.project = "invented-account"
    other = resume_agent._mk_openai_client(LLMConfig("m", provider="ollama"))
    assert (other.organization, other.project) == (None, None)
    own = resume_agent._mk_openai_client(LLMConfig("m"))
    assert own.organization == "invented-account"


def test_openai_account_settings_stay_with_openai_through_langchain(monkeypatch):
    class FakeChatOpenAI:
        def __init__(self, **kwargs):
            self.root_client, self.root_async_client = (
                types.SimpleNamespace(organization="invented", project="invented")
                for _ in range(2)
            )

    fake = types.ModuleType("langchain_openai")
    fake.ChatOpenAI = FakeChatOpenAI
    monkeypatch.setitem(sys.modules, "langchain_openai", fake)
    other = resume_agent._mk_langchain_llm(LLMConfig("m", provider="ollama"))
    for client in (other.root_client, other.root_async_client):
        assert (client.organization, client.project) == (None, None)
    own = resume_agent._mk_langchain_llm(LLMConfig("m"))
    assert own.root_client.project == own.root_async_client.project == "invented"


def test_an_unknown_provider_needs_an_address(clients):
    session = _session(LLMConfig("m", provider="my-own"), auto_persist=False)
    with pytest.raises(ValueError, match="my-own.*base_url"):
        session.chat("hello")
    assert clients == []


def test_a_given_organization_is_used_on_the_direct_route(clients):
    config = LLMConfig("m", provider="ollama", extra_params={"organization": "given"})
    client = resume_agent._mk_openai_client(config)
    assert clients[0]["organization"] == client.organization == "given"


def test_a_given_organization_has_not_the_project_of_the_environment(clients):
    openai = sys.modules["openai"]
    openai.OpenAI.project = "of-the-environment"
    config = LLMConfig("m", extra_params={"organization": "given"})
    client = resume_agent._mk_openai_client(config)
    assert (client.organization, client.project) == ("given", None)


def test_a_client_that_cannot_be_made_is_a_config_error(clients, monkeypatch):
    def refuse(**_):
        raise RuntimeError("The api_key option must be set")

    monkeypatch.setattr(sys.modules["openai"], "OpenAI", refuse)
    with pytest.raises(resume_agent.ConfigError, match="api_key"):
        _session(LLMConfig("m"), auto_persist=False).chat("hello")


def test_langchain_gets_the_same_endpoint():
    config = LLMConfig("m", provider="ollama", max_tokens=5, extra_params={"seed": 1})
    kwargs = config.to_langchain_kwargs()
    assert kwargs["base_url"] == "http://localhost:11434/v1"
    assert kwargs["api_key"]
    assert (kwargs["max_tokens"], kwargs["seed"]) == (5, 1)
    assert not {"api_key", "base_url"} & set(LLMConfig("m").to_langchain_kwargs())


@pytest.mark.parametrize(
    "url_name, key_name",
    [("base_url", "api_key"), ("openai_api_base", "openai_api_key")],
)
def test_endpoint_given_in_extra_params_is_honoured(clients, url_name, key_name):
    config = LLMConfig(
        "m",
        api_key="not-this-key",
        base_url="https://not-this.example/v1",
        extra_params={url_name: "https://llm.example/v1", key_name: FAKE_KEY},
    )
    _session(config, auto_persist=False).chat("hello")
    expected = {"api_key": FAKE_KEY, "base_url": "https://llm.example/v1"}
    assert clients == [expected]
    kwargs = config.to_langchain_kwargs()
    assert expected.items() <= kwargs.items()
    assert not {"openai_api_base", "openai_api_key"} & set(kwargs)


# --------------------------------------------------------------------------- #
# The LangChain route, with LangChain replaced by stand-ins
# --------------------------------------------------------------------------- #


@pytest.fixture
def langchain(clients, monkeypatch):
    """What the LangChain route was given; set ``error`` to make its call fail."""
    seen = types.SimpleNamespace(llm=None, clients=(), context=None, error=None)

    class ChatOpenAI:
        def __init__(self, **kwargs):
            seen.llm = kwargs
            account = kwargs.get("organization", "of-the-environment")
            self.root_client, self.root_async_client = seen.clients = tuple(
                types.SimpleNamespace(organization=account, project="environment")
                for _ in range(2)
            )

    class AgentExecutor:
        def __init__(self, **_):
            pass

        def invoke(self, context):
            seen.context = context
            if seen.error:
                raise seen.error
            return {"output": "an answer"}

    parts = {
        "langchain_openai": {"ChatOpenAI": ChatOpenAI},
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
    return seen


def test_langchain_calls_the_configured_server(langchain, clients):
    config = LLMConfig("m", api_key=FAKE_KEY, base_url="https://llm.example/v1")
    assert _session(config, auto_persist=False).chat("hello") == "an answer"
    assert langchain.llm["base_url"] == "https://llm.example/v1"
    assert langchain.llm["api_key"] == FAKE_KEY
    assert langchain.context["input"] == "hello"
    assert clients == [], "the direct route is not used"


def test_a_failed_langchain_call_says_why_without_the_key(langchain):
    langchain.error = RuntimeError(f"401: bad key {FAKE_KEY}")
    url = "https://llm.example/v1"
    given = _session(LLMConfig("m", api_key=FAKE_KEY, base_url=url), auto_persist=False)
    reply = given.chat("hello")
    assert isinstance(reply, resume_agent.FailedReply)
    assert reply == "Error: 401: bad key ***"

    langchain.error = ValueError({"message": f"bad key {FAKE_KEY}"})
    assert "bad key ***" in given.chat("hello")

    langchain.error = RuntimeError("401")
    without = _session(LLMConfig("m", base_url=url), auto_persist=False)
    assert "No api_key was given for llm.example" in without.chat("hello")


def test_a_config_mistake_is_raised_through_langchain_too(langchain):
    langchain.error = resume_agent.ConfigError("No known address for 'my-own'")
    session = _session(LLMConfig("m"), auto_persist=False)
    with pytest.raises(ValueError, match="my-own"):
        session.chat("hello")
    assert session.history == []


@pytest.mark.parametrize("name", ["organization", "openai_organization"])
def test_an_organization_that_is_given_goes_to_any_server(langchain, name):
    config = LLMConfig("m", provider="ollama", extra_params={name: "given"})
    _session(config, auto_persist=False).chat("hello")
    for client in langchain.clients:
        assert (client.organization, client.project) == ("given", None)


@pytest.mark.parametrize(
    "config, kept",
    [
        ({"base_url": "https://api.openai.com/v1"}, True),
        ({"provider": "anthropic"}, False),
        ({"provider": "together"}, False),
    ],
)
def test_the_account_of_the_environment_is_for_openai(langchain, config, kept):
    config = LLMConfig("m", api_key=FAKE_KEY, **config)
    _session(config, auto_persist=False).chat("hello")
    for client in langchain.clients:
        assert (client.project == "environment") is kept
        assert (client.organization == "of-the-environment") is kept


def test_a_given_key_wins_over_the_environment(keys_in_the_environment):
    for provider in KEY_VARIABLES:
        config = LLMConfig("m", provider=provider, api_key=FAKE_KEY)
        assert config.client_kwargs()["api_key"] == FAKE_KEY


def test_spaces_around_an_address_do_not_count(clients):
    config = LLMConfig("m", api_key=FAKE_KEY, base_url=" https://llm.example/v1\n")
    assert config.client_kwargs()["base_url"] == "https://llm.example/v1"


def test_the_hint_for_a_known_address_over_http(clients, monkeypatch):
    client = _failing_with("401")
    monkeypatch.setattr(resume_agent, "_mk_openai_client", lambda _: client)
    config = LLMConfig("m", base_url="http://api.openai.com/v1")
    answer = _session(config, auto_persist=False).chat("hello")
    assert "OPENAI_API_KEY is, over https" in answer


# --------------------------------------------------------------------------- #
# Saved sessions
# --------------------------------------------------------------------------- #


def test_saved_files_hold_no_credential(clients, data_root):
    config = LLMConfig(
        "m",
        api_key=FAKE_KEY,
        base_url=f"https://user:{FAKE_KEY}@llm.example:8443/v1",
        max_tokens=7,
        extra_params={
            "openai_api_key": FAKE_KEY,
            "default_headers": {"X-Any": FAKE_KEY},
            "model_kwargs": {"access_token": FAKE_KEY},
            "openai_proxy": f"http://me:{FAKE_KEY}@proxy.example:1",
            "seed": 1,
            "response_format": {"properties": {"authors": {}}, "required": ["authors"]},
        },
    )
    session = _session(config)
    with pytest.warns(UserWarning, match="default_headers.*model_kwargs.*proxy") as w:
        session.chat("hello")
    assert "base_url" not in str(w[0].message)

    files = sorted(
        (data_root / "resume_agent_sessions").glob(session.session_id + ".*")
    )
    assert [f.suffix for f in files] == [".json", ".pkl"]
    for file in files:
        assert FAKE_KEY.encode() not in file.read_bytes()

    saved = json.loads(files[0].read_text())["llm_config"]
    assert saved["base_url"] == "https://llm.example:8443/v1"
    assert saved["max_tokens"] == 7
    assert saved["extra_params"] == {
        "seed": 1,
        "response_format": {"properties": {"authors": {}}, "required": ["authors"]},
    }
    # The live session keeps what it was given.
    assert session.llm_config.api_key == FAKE_KEY
    assert session.llm_config.extra_params["openai_api_key"] == FAKE_KEY


def test_model_settings_in_extra_params_are_saved(clients):
    extra = {"max_tokens": 5, "temperature": 0.1, "top_p": 0.5}
    session = _session(LLMConfig("m", extra_params=extra))
    session.save()
    assert ResumeSession.load(session.session_id).llm_config.extra_params == extra


def test_the_saved_address_has_no_query_and_no_fragment(clients):
    session = _session(LLMConfig("m", base_url="https://llm.example/v1?key=x#y"))
    session.save()
    loaded = ResumeSession.load(session.session_id)
    assert loaded.llm_config.base_url == "https://llm.example/v1"


@dataclass
class ConfigWithMore(LLMConfig):
    token: str = ""
    lock: object = field(default_factory=threading.Lock)  # cannot be copied


def test_a_config_with_more_fields_is_saved_without_them(clients):
    session = _session(ConfigWithMore("m", token=FAKE_KEY))
    with pytest.warns(UserWarning, match="token"):
        path = session.save()
    assert FAKE_KEY.encode() not in path.read_bytes()
    assert ResumeSession.load(session.session_id).llm_config == LLMConfig("m")


def test_a_session_saves_to_the_folder_it_was_given(clients, data_root, tmp_path):
    session = _session(LLMConfig("m"), data_dir=tmp_path / "mine")
    assert session.save().parent == tmp_path / "mine"
    assert session.save(data_dir=tmp_path / "other").parent == tmp_path / "other"
    by_hand = _session(LLMConfig("m"), data_dir=tmp_path / "hand", auto_persist=False)
    assert by_hand.save().parent == tmp_path / "hand"
    loaded = ResumeSession.load(by_hand.session_id, data_dir=tmp_path / "hand")
    assert loaded.save().parent == tmp_path / "hand"
    assert not data_root.exists()


def test_a_loaded_session_keeps_its_snapshots(clients):
    session = _session(LLMConfig("m"))
    session.chat("hello")
    loaded = ResumeSession.load(session.session_id)
    assert loaded.snapshots == session.snapshots != []
    loaded.save()
    assert ResumeSession.load(session.session_id).snapshots == session.snapshots


def test_the_key_is_not_shown_in_the_repr():
    config = LLMConfig("m", api_key=FAKE_KEY, extra_params={"api_key": FAKE_KEY})
    assert FAKE_KEY not in repr(config)


def _failing_with(message):
    def _create(**_):
        raise RuntimeError(message)

    return types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=_create))
    )


@pytest.mark.parametrize("where", ["config", "extra_params", "environment"])
def test_an_error_text_does_not_hold_the_key(clients, monkeypatch, where):
    given = {
        "config": {"api_key": FAKE_KEY},
        "extra_params": {"extra_params": {"api_key": FAKE_KEY}},
        "environment": {},
    }[where]
    if where == "environment":
        monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)
    config = LLMConfig("m", **given)
    client = _failing_with(f"bad key {FAKE_KEY}")
    monkeypatch.setattr(resume_agent, "_mk_openai_client", lambda _: client)

    session = _session(config, auto_persist=False)
    texts = [
        session.chat("hello"),
        session._generate_with_llm("a prompt"),
        ExpansionAgent(llm_config=config).expand("text", {}),
        DistillationAgent(llm_config=config).distill("text"),
        str(list(MatchingAgent(llm_config=config).find_matches("a", "b"))),
        str(list(SearchAgent(llm_config=config).search("query"))),
    ]
    for text in texts:
        assert "bad key ***" in text and FAKE_KEY not in text
        assert "pip install" not in text


def test_an_error_without_a_key_says_so(clients, monkeypatch):
    client = _failing_with("401")
    monkeypatch.setattr(resume_agent, "_mk_openai_client", lambda _: client)
    config = LLMConfig("m", base_url="https://llm.example/v1")
    answer = _session(config, auto_persist=False).chat("hello")
    assert "No api_key was given for llm.example" in answer


def test_an_answer_is_kept_as_it_is(clients, monkeypatch):
    session = _session(LLMConfig("m", provider="ollama", api_key="ollama"))
    monkeypatch.setattr(session, "_process_with_supervisor", lambda _: "Ran ollama")
    assert session.chat("hello") == "Ran ollama"


@pytest.mark.parametrize("error", [ValueError, KeyboardInterrupt])
def test_a_chat_that_fails_takes_only_its_turn_back(clients, monkeypatch, error):
    session = _session(LLMConfig("m"), auto_persist=False)
    session.chat("first")

    def _fail(_):
        session._memory.add_turn("user", "meanwhile")
        raise error()

    monkeypatch.setattr(session, "_process_with_supervisor", _fail)
    with pytest.raises(error):
        session.chat("second")
    assert [t.content for t in session.history] == ["first", "[]", "meanwhile"]


@pytest.mark.parametrize("failing", [".json", ".pkl"])
def test_a_save_that_fails_keeps_the_earlier_one(
    clients, monkeypatch, data_root, failing
):
    session = _session(LLMConfig("m"), name="first")
    session.save()
    replace = os.replace

    def _replace(source, target):
        if str(target).endswith(failing):
            _disk_full()
        replace(source, target)

    monkeypatch.setattr(resume_agent.os, "replace", _replace)
    session.name = "second"
    with pytest.raises(OSError):
        session.save()
    assert ResumeSession.load(session.session_id).name == "first"
    names = [p.name for p in (data_root / "resume_agent_sessions").iterdir()]
    assert not [name for name in names if name.endswith(".part")]


def _disk_full(*args):
    raise OSError("no space left")


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
def test_session_files_are_private_to_their_owner(clients, data_root):
    session = _session(LLMConfig("m"))
    path = session.save()
    for file in (path, path.with_suffix(".json")):
        file.chmod(0o644)  # as a file saved by an older version
    session.save()
    for file in (path, path.with_suffix(".json")):
        assert stat.S_IMODE(file.stat().st_mode) == 0o600


def test_a_saved_session_loads_and_takes_a_key_again(clients):
    session = _session(LLMConfig("m", api_key=FAKE_KEY), name="first")
    session.chat("hello")

    loaded = ResumeSession.load(session.session_id)
    assert loaded.name == "first"
    assert [t.content for t in loaded.history] == [t.content for t in session.history]
    assert loaded.llm_config == LLMConfig("m")

    again = ResumeSession.load(
        session.session_id, llm_config=LLMConfig("m", api_key="another-invented-key")
    )
    clients.clear()
    again.chat("more")
    assert clients[0]["api_key"] == "another-invented-key"


# --------------------------------------------------------------------------- #
# Sessions of an older version
# --------------------------------------------------------------------------- #


def _old_session_data(session_id, *, api_key=FAKE_KEY):
    """A session record in the older form."""
    return {
        "session_id": session_id,
        "job_info": "an old job",
        "candidate_info": "an old candidate",
        "mode": "manual",
        "history": [
            {"role": "user", "content": "hi", "timestamp": "2025-01-01", "metadata": {}}
        ],
        "state": {"candidate": {"raw_info": "an old candidate"}},
        "snapshots": [],
        "created_at": "2025-01-01T00:00:00",
        "updated_at": "2025-01-02T00:00:00",
        "llm_config": {
            "model": "m",
            "temperature": 0.7,
            "max_tokens": None,
            "top_p": 1.0,
            "provider": "openai",
            "api_key": api_key,
            "base_url": None,
            "extra_params": {},
        },
        "name": None,
    }


def _write_old_session(folder, session_id):
    folder.mkdir(parents=True, exist_ok=True)
    data = _old_session_data(session_id)
    (folder / f"{session_id}.pkl").write_bytes(pickle.dumps(data))
    (folder / f"{session_id}.json").write_text(json.dumps(data))


def test_an_older_file_loads_and_is_saved_in_the_current_form(clients, tmp_path):
    _write_old_session(tmp_path, "old1")
    session = ResumeSession.load("old1", data_dir=tmp_path)
    assert session.job_info == "an old job"
    assert len(session.history) == 1

    session.save(data_dir=tmp_path)
    for file in tmp_path.glob("old1.*"):
        assert FAKE_KEY.encode() not in file.read_bytes()


@pytest.mark.parametrize("folder_exists", [False, True])
def test_old_folder_is_brought_over_once(data_root, tmp_path, folder_exists):
    legacy, target = tmp_path / "old_sessions", data_root / "resume_agent_sessions"
    _write_old_session(legacy, "old1")
    _write_old_session(legacy, "old2")
    if folder_exists:
        target.mkdir(parents=True)

    store = SessionStore()
    assert sorted(store) == ["old1", "old2"]
    assert store["old1"].job_info == "an old job"
    for file in target.glob("old*"):
        assert FAKE_KEY.encode() not in file.read_bytes()
    assert len(list(legacy.iterdir())) == 4, "the old folder is left as it was"

    del store["old1"]
    assert list(SessionStore()) == ["old2"], "a deleted session stays deleted"


def test_bringing_over_keeps_the_newer_file_and_skips_a_broken_one(data_root, tmp_path):
    legacy, target = tmp_path / "old_sessions", data_root / "resume_agent_sessions"
    for session_id in ("both", "fine"):
        _write_old_session(legacy, session_id)
    (legacy / "broken.pkl").write_bytes(b"not a pickle")
    newer = {**_old_session_data("both"), "job_info": "the newer job"}
    target.mkdir(parents=True)
    (target / "both.pkl").write_bytes(pickle.dumps(newer))
    (target / "both.json").write_text(json.dumps(newer))

    with pytest.warns(UserWarning, match="broken.pkl"):
        store = SessionStore()
    assert sorted(store) == ["both", "fine"]
    assert store["both"].job_info == "the newer job"
    # the sessions that were already there are in the current form too
    for file in target.glob("*.*"):
        assert FAKE_KEY.encode() not in file.read_bytes()


def test_a_second_start_rewrites_no_session(clients, data_root, monkeypatch):
    target = data_root / "resume_agent_sessions"
    assert list(SessionStore()) == []
    session = _session(LLMConfig("m"))
    session.save()
    monkeypatch.setattr(resume_agent, "_write_session_data", _disk_full)
    assert list(SessionStore()) == [session.session_id]
    assert (target / resume_agent._MIGRATED_MARKER).read_text() == ""


@pytest.mark.parametrize("unreadable", ["a folder", "not text"])
def test_an_unreadable_marker_does_not_stop_the_store(data_root, unreadable):
    marker = data_root / "resume_agent_sessions" / resume_agent._MIGRATED_MARKER
    marker.parent.mkdir(parents=True)
    if unreadable == "a folder":
        marker.mkdir()
    else:
        marker.write_bytes(b"\xff\xfe\xff")
    with pytest.warns(UserWarning, match="Could not read"):
        assert list(SessionStore()) == []


def test_only_what_the_disk_refused_is_tried_again(data_root, tmp_path, monkeypatch):
    legacy, target = tmp_path / "old_sessions", data_root / "resume_agent_sessions"
    for session_id in ("a", "b", "c"):
        _write_old_session(legacy, session_id)
    write = resume_agent._write_session_data
    written = []

    def _write(folder, session_id, data):
        if session_id == "b":
            _disk_full()
        written.append(session_id)
        return write(folder, session_id, data)

    with monkeypatch.context() as m:
        m.setattr(resume_agent, "_write_session_data", _write)
        with pytest.warns(UserWarning, match="b.pkl"):
            store = SessionStore()
        assert sorted(store) == ["a", "c"]
        del store["a"]
        with pytest.warns(UserWarning, match="b.pkl"):
            assert list(SessionStore()) == ["c"]
        assert written == ["a", "c"]
    assert sorted(SessionStore()) == ["b", "c"]
    assert (target / resume_agent._MIGRATED_MARKER).read_text() == ""


def test_a_full_disk_does_not_stop_the_store(tmp_path, monkeypatch):
    _write_old_session(tmp_path / "old_sessions", "old1")
    with monkeypatch.context() as m:
        m.setattr(resume_agent.os, "replace", _disk_full)
        with pytest.warns(UserWarning, match="old1.pkl"):
            assert list(SessionStore()) == []
    assert list(SessionStore()) == ["old1"]


def test_a_session_that_cannot_be_written_stops_no_other(tmp_path):
    legacy = tmp_path / "old_sessions"
    _write_old_session(legacy, "fine")
    odd = {**_old_session_data("odd"), "state": {("a", "tuple"): 1}}  # not for JSON
    (legacy / "odd.pkl").write_bytes(pickle.dumps(odd))
    with pytest.warns(UserWarning, match="odd.pkl"):
        assert list(SessionStore()) == ["fine"]
    assert list(SessionStore()) == ["fine"]
