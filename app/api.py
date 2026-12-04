import os

from fastapi import FastAPI, HTTPException
from opentelemetry import trace
from pydantic import BaseModel

from app.negocio import calcular_compra_completa, calcular_envio
from app.observabilidad import (
    COMPRAS_MONTO_TOTAL,
    COMPRAS_TOTAL,
    configurar_observabilidad,
)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DEPLOYMENT_SLOT = os.getenv("DEPLOYMENT_SLOT", "local")

app = FastAPI(
    title="Tienda DevOps Final",
    version=APP_VERSION,
    telemetry={"tracing": False, "metrics": False, "logs": False},
)
configurar_observabilidad(app, APP_VERSION, DEPLOYMENT_SLOT)
tracer = trace.get_tracer("tienda-devops")


class Compra(BaseModel):
    precio: float
    descuento: float


@app.get("/")
def inicio():
    return {
        "mensaje": f"Tienda DevOps {APP_VERSION}",
        "slot": DEPLOYMENT_SLOT,
    }


@app.post("/compra")
def realizar_compra(compra: Compra):
    with tracer.start_as_current_span("negocio.calcular_compra_completa") as span:
        span.set_attribute("compra.precio", compra.precio)
        span.set_attribute("compra.descuento", compra.descuento)
        try:
            resultado = calcular_compra_completa(compra.precio, compra.descuento)
        except ValueError as exc:
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(exc))
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        envio_gratis = resultado["envio"] == 0.0
        span.set_attribute("compra.total", resultado["total"])
        span.set_attribute("compra.envio_gratis", envio_gratis)

        COMPRAS_TOTAL.labels(
            envio_gratis=str(envio_gratis).lower(),
            version=APP_VERSION,
            slot=DEPLOYMENT_SLOT,
        ).inc()
        COMPRAS_MONTO_TOTAL.labels(
            version=APP_VERSION,
            slot=DEPLOYMENT_SLOT,
        ).inc(resultado["total"])

        return resultado


@app.get("/envio/{subtotal}")
def consultar_envio(subtotal: float):
    try:
        costo = calcular_envio(subtotal)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "subtotal": subtotal,
        "envio": costo,
        "envio_gratis": costo == 0.0,
    }


@app.get("/health")
def health():
    return {
        "estado": "ok",
        "version": APP_VERSION,
        "slot": DEPLOYMENT_SLOT,
    }


@app.get("/version")
def obtener_version():
    return {
        "aplicacion": "Tienda DevOps",
        "version": APP_VERSION,
        "slot": DEPLOYMENT_SLOT,
    }
