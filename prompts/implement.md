# Build {{title}} {{version}} with {{framework_name}}

You are implementing an agent from the Agent-nest catalog. Build it in a new repository I own, using {{framework_name}}. The plain-English description says what the agent is for; the Open Agent Spec document is the definition you must match. Both are included below and are also at:

- Description: {{agent_md_url}}
- Spec (Open Agent Spec {{agentspec_version}}): {{spec_url}}
- Agent-nest layer (model roles, tools, secrets, tests): {{nest_url}}

## Framework notes: {{framework_name}}

{{framework_notes}}

## Requirements (Agent-nest implementation contract v1)

1. **Behaviour.** Match the spec: same inputs ({{inputs}}), same outputs ({{outputs}}), same tools, and the system prompt as written. Fill `{{placeholders}}` in the system prompt from the run's inputs. Use `agent.md` to resolve anything the spec leaves open.
2. **Models are parameters.** Never hard-code a provider or model. For each model role ({{roles}}), read `NEST_PROVIDER_<ROLE>` and `NEST_MODEL_<ROLE>` from the environment (for example `NEST_PROVIDER_PLANNER=anthropic`). Read provider API keys from their usual environment variables. Support at least two providers.
3. **Tools.** Implement every tool the spec lists, with the same names, inputs and outputs. Connect MCP toolboxes to the URL given in `nest.yaml`. Read secrets only from these environment variables: {{secrets}}.
4. **HTTP interface.** Serve on `$PORT` (default 8080):
    - `GET /healthz` returns `{"status": "ok", "agent": "{{agent}}", "version": "{{version}}"}`
    - `GET /.well-known/agent-card.json` returns an A2A agent card (name, description, version, skills)
    - `POST /invoke` takes `{"inputs": {...}}` and returns `{"outputs": {...}}` using the spec's output names
5. **Observability.** When `OTEL_EXPORTER_OTLP_ENDPOINT` is set, export OpenTelemetry traces that follow the GenAI semantic conventions. Add the resource attributes `agent_nest.agent={{agent}}`, `agent_nest.spec_version={{version}}` and `agent_nest.framework={{framework}}`.
6. **Tests.** Turn each test case in `nest.yaml` into an automated test. Mock the model and network calls so the tests run offline.
7. **Packaging.** Add a `Dockerfile` that runs the agent, and a `README.md` explaining how to configure models and run it locally.
8. **Manifest.** Add `agent-nest.yaml` at the repository root, exactly like this, with your repository URL filled in:

```yaml
apiVersion: agent-nest/v1
kind: Implementation
agent: {{agent}}@{{version}}
framework: {{framework}}
origin:
  external:
    repo: https://github.com/<you>/<repo>
    tag: v{{version}}
spec_sha256: {{spec_sha256}}
compatible_targets: [local, container]
```

When everything works, commit it, push it to GitHub, and create the tag `v{{version}}`.

## Connect it to the catalog (optional)

To list your implementation on Agent-nest, open {{connect_url}} and give your repository URL and tag. After review it appears on the agent's page with a link to your repo.

## Plain-English description (agent.md)

{{agent_md}}

## Open Agent Spec (agentspec.yaml)

```yaml
{{spec_yaml}}
```

## Agent-nest layer (nest.yaml)

```yaml
{{nest_yaml}}
```
