"""Validate an Agent-nest registry checkout.

Usage: python scripts/validate_registry.py <path-to-registry>

Checks every file against the JSON Schemas in ../schema, checks that agent
references resolve, and loads every agentspec.yaml with the Open Agent Spec SDK.
"""
import json, pathlib, re, sys
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SCHEMA_DIR = pathlib.Path(__file__).resolve().parent.parent / "schema"
schemas = {p.name: json.loads(p.read_text()) for p in SCHEMA_DIR.glob("*.json")}
refs = Registry().with_resources((n, Resource.from_contents(s)) for n, s in schemas.items())
V = {n: Draft202012Validator(s, registry=refs) for n, s in schemas.items()}
errors: list[str] = []

def check(name, data, path):
    for e in V[name].iter_errors(data):
        errors.append(f"{path}: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}")

def front_matter(path):
    text = path.read_text()
    if not text.startswith("---\n"):
        errors.append(f"{path}: missing front matter"); return {}
    return yaml.safe_load(text.split("---\n", 2)[1]) or {}

root = pathlib.Path(sys.argv[1])
versions = set()
for p in root.glob("agents/*/versions/*/nest.yaml"):
    d = yaml.safe_load(p.read_text()); check("agent-version.schema.json", d, p)
    name, ver = p.parts[-4], p.parts[-2]
    if d["metadata"]["name"] != name or d["metadata"]["version"] != ver:
        errors.append(f"{p}: metadata name/version must match folder {name}/{ver}")
    if not (p.parent / d["metadata"]["source"]).exists():
        errors.append(f"{p}: source {d['metadata']['source']} not found (each version keeps its own agent.md)")
    versions.add(f"{name}@{ver}")
    spec = p.parent / d["spec"]["agentspec"]
    try:
        from pyagentspec.serialization import AgentSpecDeserializer
        text = spec.read_text()
        # Secrets are serialized as $component_ref placeholders that the runtime
        # fills from its secret store; give them dummy values to validate.
        secret_refs = set(re.findall(r"\$component_ref:\s*(\S+)", text))
        AgentSpecDeserializer().from_yaml(text, components_registry={r: {"_": "<secret>"} for r in secret_refs} or None)
    except Exception as e:  # noqa: BLE001
        errors.append(f"{spec}: not a valid Agent Spec document: {e}")
for p in root.glob("problems/*/problem.md"):
    check("problem.schema.json", front_matter(p), p)
for p in root.glob("problems/*/solutions/*/solution.md"):
    fm = front_matter(p); check("solution.schema.json", fm, p)
    if fm.get("problem") != p.parts[-4]:
        errors.append(f"{p}: problem must be {p.parts[-4]}")
for p in root.glob("problems/*/solutions/*/agentic-solution.yaml"):
    d = yaml.safe_load(p.read_text()); check("agentic-solution.schema.json", d, p)
    for a in d.get("agents", []):
        if a["ref"] not in versions:
            errors.append(f"{p}: agent {a['ref']} not found in agents/")
for p in root.glob("agents/*/versions/*/implementations/*/impl.yaml"):
    check("implementation.schema.json", yaml.safe_load(p.read_text()), p)
for p in root.glob("deployments/*.yaml"):
    check("deployment.schema.json", yaml.safe_load(p.read_text()), p)

print("\n".join(errors) or f"OK: {len(versions)} agent versions valid")
sys.exit(1 if errors else 0)
