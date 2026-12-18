"""OpenTelemetry tracing, on when OTEL_EXPORTER_OTLP_ENDPOINT is set (e.g. a collector or Langfuse)."""
from __future__ import annotations


def setup_tracing(version, framework: str) -> None:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({
        "service.name": version.name,
        "service.version": version.version,
        "agent_nest.agent": version.name,
        "agent_nest.spec_version": version.version,
        "agent_nest.framework": framework,
    }))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    if framework == "langgraph":
        from openinference.instrumentation.langchain import LangChainInstrumentor
        LangChainInstrumentor().instrument(tracer_provider=provider)
