import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.negocio import calcular_compra_completa, calcular_envio

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DEPLOYMENT_SLOT = os.getenv("DEPLOYMENT_SLOT", "local")

app = FastAPI(title="Tienda DevOps Final", version=APP_VERSION)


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
    try:
        resultado = calcular_compra_completa(compra.precio, compra.descuento)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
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
