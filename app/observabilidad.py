import json
import logging
import os
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# --- 1. METRICAS (Prometheus) ---
HTTP_REQUESTS_TOTAL = Counter(
    "tienda_http_requests_total",
    "Total de peticiones HTTP recibidas por la API",
    ["method", "path", "status", "version", "slot"],
)

HTTP_REQUEST_DURATION = Histogram(
    "tienda_http_request_duration_seconds",
    "Duracion de peticiones HTTP en segundos",
    ["method", "path", "version", "slot"],
)

COMPRAS_TOTAL = Counter(
    "tienda_compras_total",
    "Total de compras exitosas procesadas",
    ["envio_gratis", "version", "slot"],
)

COMPRAS_MONTO_TOTAL = Counter(
    "tienda_compras_monto_total",
    "Monto acumulado de compras procesadas",
    ["version", "slot"],
)

# --- 2. REGISTROS (Logs estructurados en JSON) ---
logger = logging.getLogger("tienda.observabilidad")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


def _configurar_trazas(version: str, slot: str) -> trace.Tracer:
    """Configura OpenTelemetry con soporte opcional para Jaeger (OTLP HTTP) o consola."""
    resource = Resource.create(
        {
            "service.name": "tienda-devops",
            "service.version": version,
            "deployment.environment": slot,
        }
    )
    provider = TracerProvider(resource=resource)

    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if otlp_endpoint:
        provider.add_span_processor(
            BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint))
        )

    if os.getenv("OTEL_CONSOLE_EXPORT", "false").lower() == "true":
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)
    return trace.get_tracer("tienda-devops")


def configurar_observabilidad(app: FastAPI, version: str, slot: str) -> None:
    """Registra trazas, logs JSON y endpoint /metrics en la aplicacion FastAPI."""
    tracer = _configurar_trazas(version, slot)

    @app.get("/metrics", include_in_schema=True)
    def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.middleware("http")
    async def middleware_observabilidad(request: Request, call_next):
        # Evitar ruido de trazas/logs por los scrapes periodicos de Prometheus
        if request.url.path == "/metrics":
            return await call_next(request)

        inicio = time.perf_counter()
        metodo = request.method

        with tracer.start_as_current_span(f"HTTP {metodo} {request.url.path}") as span:
            span.set_attribute("http.method", metodo)
            span.set_attribute("http.target", request.url.path)
            span.set_attribute("app.version", version)
            span.set_attribute("deployment.slot", slot)

            response = await call_next(request)

            duracion = time.perf_counter() - inicio
            ruta = request.scope.get("route")
            ruta_label = ruta.path if ruta else request.url.path
            status_code = response.status_code

            span.set_attribute("http.route", ruta_label)
            span.set_attribute("http.status_code", status_code)

            ctx = span.get_span_context()
            trace_id = format(ctx.trace_id, "032x") if ctx.trace_id else ""
            span_id = format(ctx.span_id, "016x") if ctx.span_id else ""

            # Registrar metricas Prometheus
            HTTP_REQUESTS_TOTAL.labels(
                method=metodo,
                path=ruta_label,
                status=str(status_code),
                version=version,
                slot=slot,
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                method=metodo,
                path=ruta_label,
                version=version,
                slot=slot,
            ).observe(duracion)

            # Devolver Trace ID en el encabezado HTTP para trazabilidad de punta a punta
            response.headers["X-Trace-Id"] = trace_id

            # Emitir log estructurado en JSON correlacionado con trace_id
            registro = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": "WARNING" if status_code >= 400 else "INFO",
                "service": "tienda-devops",
                "version": version,
                "slot": slot,
                "method": metodo,
                "path": ruta_label,
                "status_code": status_code,
                "duration_ms": round(duracion * 1000, 2),
                "trace_id": trace_id,
                "span_id": span_id,
            }
            logger.info(json.dumps(registro, ensure_ascii=False))

            return response
