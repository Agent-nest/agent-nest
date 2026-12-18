"""Run an Agent-nest agent version on LangGraph through the official Agent Spec adapter.

Agent-nest extends the adapter in one place: an LlmConfig tagged with a ``nest_role``
gets its provider and model from the version's model profiles (see config.py), so any
provider LangChain's ``init_chat_model`` supports can be used, not only the ones the
adapter knows natively.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from pyagentspec.adapters.langgraph import AgentSpecLoader
from pyagentspec.adapters.langgraph._langgraphconverter import AgentSpecToLangGraphConverter
from pyagentspec.serialization import AgentSpecDeserializer
from pyagentspec.templating import TEMPLATE_PLACEHOLDER_REGEXP

from .config import AgentVersion
from .tools import TOOLS

_NEST_VAR = re.compile(r"\$\{nest\.([a-zA-Z0-9_.]+)\}")


class NestConverter(AgentSpecToLangGraphConverter):
    def __init__(self, version: AgentVersion, chat_model_factory=None, inputs: dict | None = None):
        super().__init__()
        self._version = version
        self._factory = chat_model_factory or (lambda c: init_chat_model(c.model, model_provider=c.provider))
        self._inputs = inputs or {}

    def _create_react_agent_with_given_info(self, *, system_prompt, **kwargs):
        # The adapter passes {{placeholders}} through verbatim; fill them from this run's inputs.
        return super()._create_react_agent_with_given_info(system_prompt=_render(system_prompt, self._inputs), **kwargs)

    def _llm_convert_to_langgraph(self, llm_config, config):  # noqa: D401
        role = (llm_config.metadata or {}).get("nest_role")
        if role:
            return self._factory(self._version.model_for(role))
        return super()._llm_convert_to_langgraph(llm_config, config)


class NestLoader(AgentSpecLoader):
    def __init__(self, version: AgentVersion, chat_model_factory=None, inputs: dict | None = None, **kwargs):
        super().__init__(**kwargs)
        self._version = version
        self._factory = chat_model_factory
        self._inputs = inputs

    @property
    def agentspec_to_runtime_converter(self):
        return NestConverter(self._version, self._factory, self._inputs)


def _substitute(text: str, version: AgentVersion) -> str:
    """Fill ${nest.*} placeholders that are not models (models are resolved per role)."""
    mcp = next((t["mcp"] for t in version.nest.get("tools", []) if "mcp" in t), "")
    values = {"tools.web_search.url": os.environ.get("NEST_WEB_SEARCH_URL", mcp)}
    return _NEST_VAR.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def _secret_components(text: str, version: AgentVersion) -> dict[str, Any]:
    """Secrets are $component_ref placeholders; fill each from env per nest.yaml secret_bindings."""
    bindings = version.nest.get("secret_bindings", {})
    out = {}
    for ref in set(re.findall(r"\$component_ref:\s*(\S+)", text)):
        mapping = bindings.get(ref, {})
        out[ref] = {k: os.environ.get(env, "") for k, env in mapping.items()}
    return out


def _render(template: str, inputs: dict[str, Any]) -> str:
    return re.sub(TEMPLATE_PLACEHOLDER_REGEXP, lambda m: str(inputs.get(m.group(1).strip(), "") or ""), template)


def build_graph(version: AgentVersion, inputs: dict[str, Any], chat_model_factory=None):
    text = _substitute(version.spec_yaml, version)
    agent = AgentSpecDeserializer().from_yaml(text, components_registry=_secret_components(text, version) or None)
    loader = NestLoader(version, chat_model_factory, inputs, tool_registry=TOOLS)
    return agent, loader.load_component(agent)


def run(version: AgentVersion, inputs: dict[str, Any], chat_model_factory=None) -> dict[str, Any]:
    agent, graph = build_graph(version, inputs, chat_model_factory)
    props = agent.inputs or []
    inputs = {**{p.title: p.json_schema["default"] for p in props if "default" in p.json_schema}, **inputs}
    missing = [p.title for p in props if p.title not in inputs and "default" not in p.json_schema]
    if missing:
        raise ValueError(f"Missing inputs: {', '.join(missing)}")
    state = {p.title: inputs.get(p.title, p.json_schema.get("default")) for p in props}
    state["messages"] = [HumanMessage(content="Inputs:\n" + json.dumps(state, indent=2) + "\n\nBegin.")]
    result = graph.invoke(state, {"recursion_limit": int(os.environ.get("NEST_MAX_STEPS", "40"))})
    structured = result.get("structured_response")
    if structured is not None:
        return structured.model_dump() if hasattr(structured, "model_dump") else dict(structured)
    return {"output": result["messages"][-1].content}
