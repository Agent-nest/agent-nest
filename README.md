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
prompts/             the implementation prompt template and per-framework notes
site/                the static website (Astro), built from the registry
```

Planned: `targets/` (local, Docker, Cloud Run, ECS Fargate, Azure Container Apps and the native agent runtimes) and reusable GitHub Actions workflows for each step.

## Implementations are built by you

Agent-nest does not build implementations itself. Every agent version page has a **Build it** prompt for each framework, rendered from [`prompts/implement.md`](prompts/implement.md) and [`prompts/frameworks.yaml`](prompts/frameworks.yaml). Paste it into your coding assistant, build the agent in your own repository, and connect it to the catalog with an issue. Add a framework by adding an entry to `frameworks.yaml`.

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
