# Agent-nest

Describe a problem in plain English, and Agent-nest takes it the rest of the way: solutions, an agentic solution, versioned agent specs, implementations in the framework you choose, deployments to the cloud or container host you choose, and monitoring. Every step is separate, so you can start or stop at any of them.

The catalog lives in [agent-nest-registry](https://github.com/Agent-nest/agent-nest-registry). This repo holds the tooling: schemas, validators, framework generators, deploy targets and the website.

## Built on open standards

- [Open Agent Specification](https://github.com/oracle/agent-spec) for agent specs
- [A2A](https://a2a-protocol.org) as the interface every deployed agent exposes
- [MCP](https://modelcontextprotocol.io) for tools
- [OpenTelemetry](https://opentelemetry.io) for traces

## Layout

```
schema/              JSON Schemas for every registry entity
scripts/             validate_registry.py and, later, the pipeline steps
runtime/python/      agent-nest-runtime: loads an agent version, resolves models, tools, HTTP server
frameworks/langgraph generator for LangGraph implementations (via the Agent Spec adapter)
site/                the static website (Astro), built from the registry
```

## Generate and run an implementation

```
pip install -e "runtime/python[langgraph]"
python frameworks/langgraph/generate.py ../agent-nest-registry/agents/solution-designer/versions/0.1.0
cd ../agent-nest-registry/agents/solution-designer/versions/0.1.0/implementations/langgraph
NEST_PROVIDER_PLANNER=anthropic NEST_MODEL_PLANNER=<model> ANTHROPIC_API_KEY=... docker compose up --build
```

Models are parameters: each spec names roles, and `NEST_PROVIDER_<ROLE>` / `NEST_MODEL_<ROLE>` (or the profiles in `nest.yaml`) pick the provider and model. Any provider LangChain's `init_chat_model` supports works.

Planned: an ADK generator, `targets/` (local, Docker, Cloud Run, ECS Fargate, Azure Container Apps and the native agent runtimes) and reusable GitHub Actions workflows for each step.

## Run the site locally

```
git clone https://github.com/Agent-nest/agent-nest-registry ../agent-nest-registry
cd site && npm ci
REGISTRY_DIR=../../agent-nest-registry npm run dev
```

The site is fully static. It deploys to GitHub Pages on every push to `main` and once a day, and also publishes `registry.json`, a machine-readable index of the whole registry.

## Validate a registry

```
pip install -r requirements.txt
python scripts/validate_registry.py ../agent-nest-registry
```

## License

Apache-2.0.
