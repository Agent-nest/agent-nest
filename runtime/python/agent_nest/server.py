"""HTTP server for one agent version.

    GET  /healthz                       liveness
    GET  /.well-known/agent-card.json   A2A-style agent card built from the spec
    POST /invoke                        {"inputs": {...}} -> {"outputs": {...}}

Run with:  AGENT_DIR=/agent uvicorn agent_nest.server:app --host 0.0.0.0 --port 8080
Full A2A JSON-RPC support is planned; the card already follows the A2A card shape.
"""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import __version__
from .config import ConfigError, load_version

VERSION = load_version(os.environ.get("AGENT_DIR", "."))
FRAMEWORK = os.environ.get("NEST_FRAMEWORK", "langgraph")
app = FastAPI(title=f"{VERSION.name} {VERSION.version}")

if os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from .tracing import setup_tracing
    setup_tracing(VERSION, FRAMEWORK)


class InvokeRequest(BaseModel):
    inputs: dict


@app.get("/healthz")
def healthz():
    return {"status": "ok", "agent": VERSION.name, "version": VERSION.version}


@app.get("/.well-known/agent-card.json")
def agent_card():
    import yaml
    spec = yaml.safe_load(VERSION.spec_yaml)
    return {
        "name": VERSION.name,
        "description": spec.get("description", ""),
        "version": VERSION.version,
        "url": os.environ.get("PUBLIC_URL", ""),
        "provider": {"organization": "Agent-nest", "url": "https://github.com/Agent-nest"},
        "capabilities": {"streaming": False},
        "defaultInputModes": ["application/json"],
        "defaultOutputModes": ["application/json"],
        "skills": [{"id": VERSION.name, "name": VERSION.name, "description": spec.get("description", ""),
                    "tags": ["agent-nest", FRAMEWORK]}],
        "metadata": {"runtime": f"agent-nest-runtime {__version__}", "framework": FRAMEWORK,
                     "inputs": spec.get("inputs", []), "outputs": spec.get("outputs", [])},
    }


@app.post("/invoke")
def invoke(req: InvokeRequest):
    if FRAMEWORK != "langgraph":
        raise HTTPException(501, f"framework {FRAMEWORK} not available in this image")
    from .langgraph_runner import run
    try:
        return {"outputs": run(VERSION, req.inputs)}
    except (ConfigError, ValueError) as e:
        raise HTTPException(400, str(e)) from e
