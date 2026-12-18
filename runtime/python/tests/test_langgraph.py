"""Runs the solution designer spec end to end on LangGraph with a scripted model and stubbed search.

Set REGISTRY_DIR to an agent-nest-registry checkout (default: ../../../agent-nest-registry).
"""
import os
import pathlib

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent_nest import tools
from agent_nest.config import ConfigError, load_version
from agent_nest.langgraph_runner import run

REGISTRY = pathlib.Path(os.environ.get("REGISTRY_DIR", pathlib.Path(__file__).parents[3] / "agent-nest-registry"))
SD = REGISTRY / "agents/solution-designer/versions/0.1.0"


class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):  # the agent binds tools; the script already knows them
        self.__dict__["bound"] = [getattr(t, "name", None) or t.get("name") or t.get("function", {}).get("name") for t in tools]
        return self


class FakeResponse:
    def __init__(self, data): self._d = data
    def raise_for_status(self): pass
    def json(self): return self._d


@pytest.fixture
def stub_search(monkeypatch):
    calls = []
    def fake_get(url, params=None, **kw):
        calls.append((url, params))
        return FakeResponse({"hits": [{"objectID": "1", "title": "Ask HN: triage tools?", "created_at": "2026-11-02",
                                       "story_text": "We drown in tickets"}]})
    monkeypatch.setattr(tools.search.httpx, "get", fake_get)
    return calls


def test_solution_designer_runs(stub_search, monkeypatch):
    monkeypatch.setenv("NEST_PROVIDER_PLANNER", "fake")
    monkeypatch.setenv("NEST_MODEL_PLANNER", "scripted")
    script = iter([
        AIMessage(content="", tool_calls=[{"id": "t1", "name": "search_hacker_news",
                                           "args": {"query": "support ticket triage", "limit": 5}}]),
        AIMessage(content="", tool_calls=[{"id": "t2", "name": "AgentOutputModel",
                                           "args": {"solutions": "1. Auto-route tickets by topic. Success: median triage under 5 min."}}]),
    ])
    model = ScriptedModel(messages=script)
    out = run(load_version(SD), {"problem": "Support inbox gets 2,000 tickets a day"}, chat_model_factory=lambda c: model)
    assert out["solutions"].startswith("1. Auto-route")
    assert stub_search and "hn.algolia.com" in stub_search[0][0]
    assert {"search_hacker_news", "search_github_issues"} <= set(model.__dict__["bound"])


def test_missing_model_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("NEST_PROVIDER_PLANNER", raising=False)
    monkeypatch.delenv("NEST_MODEL_PLANNER", raising=False)
    monkeypatch.setenv("NEST_PROFILE", "deploy")
    with pytest.raises(ConfigError, match="NEST_PROVIDER_PLANNER"):
        load_version(SD).model_for("planner")


def test_missing_input_is_rejected(monkeypatch):
    monkeypatch.setenv("NEST_PROVIDER_PLANNER", "fake")
    monkeypatch.setenv("NEST_MODEL_PLANNER", "x")
    with pytest.raises(ValueError, match="problem"):
        run(load_version(SD), {}, chat_model_factory=lambda c: ScriptedModel(messages=iter([])))
