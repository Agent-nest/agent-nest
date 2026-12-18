"""Reads an agent version folder (nest.yaml + agentspec.yaml) and resolves model choices.

Models are parameters. nest.yaml declares roles and maps each role to a provider and
model per profile (dev, test, eval, deploy). At run time:

    NEST_PROFILE             picks the profile (default: dev)
    NEST_PROVIDER_<ROLE>     overrides the provider for a role, e.g. NEST_PROVIDER_PLANNER=anthropic
    NEST_MODEL_<ROLE>        overrides the model for a role
"""
from __future__ import annotations

import os
import pathlib
import re
from dataclasses import dataclass

import yaml

PLACEHOLDER = re.compile(r"^<.*>$")


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class ModelChoice:
    provider: str
    model: str


@dataclass
class AgentVersion:
    dir: pathlib.Path
    nest: dict
    spec_yaml: str

    @property
    def name(self) -> str:
        return self.nest["metadata"]["name"]

    @property
    def version(self) -> str:
        return self.nest["metadata"]["version"]

    def model_for(self, role: str, profile: str | None = None) -> ModelChoice:
        profile = profile or os.environ.get("NEST_PROFILE", "dev")
        profiles = self.nest.get("models", {}).get("profiles", {})
        if profile not in profiles:
            raise ConfigError(f"Unknown profile {profile!r}; nest.yaml has {sorted(profiles)}")
        choice = dict(profiles[profile].get(role, {}))
        env = role.upper().replace("-", "_")
        choice["provider"] = os.environ.get(f"NEST_PROVIDER_{env}", choice.get("provider", ""))
        choice["model"] = os.environ.get(f"NEST_MODEL_{env}", choice.get("model", ""))
        for key in ("provider", "model"):
            if not choice[key] or PLACEHOLDER.match(choice[key]):
                raise ConfigError(
                    f"No {key} set for role {role!r} in profile {profile!r}. "
                    f"Set it in nest.yaml or with NEST_{key.upper()}_{env}."
                )
        return ModelChoice(choice["provider"], choice["model"])


def load_version(path: str | os.PathLike) -> AgentVersion:
    d = pathlib.Path(path)
    nest = yaml.safe_load((d / "nest.yaml").read_text())
    spec_yaml = (d / nest["spec"]["agentspec"]).read_text()
    return AgentVersion(d, nest, spec_yaml)
