"""Where the resume agent sends its model calls, and what a saved session holds.

No network and no real key: ``openai`` is replaced by a recorder, and LangChain is
hidden so that a chat takes the direct path. All data here is invented.
"""

import json
import os
import pickle
import stat
import sys
import types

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


def test_the_openai_key_goes_to_openai_only(clients, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "invented-openai-key")
    config = LLMConfig("m", api_key=FAKE_KEY, base_url="https://llm.example/v1")
    session = _session(config)
    session.save()

    # loaded without its key, the session keeps its address
    ResumeSession.load(session.session_id).chat("hello")
    (kwargs,) = clients
    assert kwargs["base_url"] == "https://llm.example/v1"
    assert kwargs["api_key"] not in (None, FAKE_KEY, "invented-openai-key")
    # None: the client reads OPENAI_API_KEY
    own = LLMConfig("m", base_url="https://api.openai.com/v1")
    assert own.client_kwargs()["api_key"] is None


@pytest.mark.parametrize(
    "provider, variable, host",
    [
        ("anthropic", "ANTHROPIC_API_KEY", "api.anthropic.com"),
        ("together", "TOGETHER_API_KEY", "api.together.xyz"),
    ],
)
def test_a_known_provider_needs_its_key(clients, monkeypatch, provider, variable, host):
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


def test_an_unknown_provider_needs_an_address(clients):
    session = _session(LLMConfig("m", provider="my-own"), auto_persist=False)
    with pytest.raises(ValueError, match="my-own.*base_url"):
        session.chat("hello")
    assert clients == []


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
            "model_kwargs": {"access_token": FAKE_KEY, "top_k": 3},
            "fallbacks": [{"Client_Secret": FAKE_KEY, "model": "n"}],
            "proxy": f"http://me:{FAKE_KEY}@proxy.example:1?token={FAKE_KEY}&v=2",
            "auth": [FAKE_KEY],
            "api_keys": [FAKE_KEY],
            "password": FAKE_KEY,
            "Session-Cookie": FAKE_KEY,
            "seed": 1,
        },
    )
    session = _session(config)
    session.chat("hello")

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
        "model_kwargs": {"top_k": 3},
        "fallbacks": [{"model": "n"}],
        "proxy": "http://proxy.example:1?v=2",
        "seed": 1,
    }
    # The live session keeps what it was given.
    assert session.llm_config.api_key == FAKE_KEY
    assert session.llm_config.extra_params["openai_api_key"] == FAKE_KEY


def test_the_key_is_not_shown_in_the_repr():
    config = LLMConfig("m", api_key=FAKE_KEY, extra_params={"api_key": FAKE_KEY})
    assert FAKE_KEY not in repr(config)


def test_an_answer_that_quotes_the_key_is_kept_without_it(clients, monkeypatch):
    session = _session(LLMConfig("m", api_key=FAKE_KEY))
    monkeypatch.setattr(
        session, "_process_with_supervisor", lambda _: f"Error: bad key {FAKE_KEY}"
    )
    assert session.chat("hello") == "Error: bad key ***"


def test_an_unusable_address_does_not_stop_a_save(clients):
    session = _session(LLMConfig("m", base_url="http://[::1/v1"))
    session.save()
    assert ResumeSession.load(session.session_id).llm_config.base_url is None


def test_a_save_that_fails_keeps_the_earlier_one(clients, monkeypatch, data_root):
    session = _session(LLMConfig("m"), name="first")
    session.save()
    monkeypatch.setattr(resume_agent.os, "replace", _disk_full)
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


def test_bringing_over_is_tried_again_after_a_full_disk(tmp_path, monkeypatch):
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
