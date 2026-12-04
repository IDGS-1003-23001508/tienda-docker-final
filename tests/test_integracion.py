import pytest
from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_endpoint_inicio():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Tienda DevOps" in resp.json()["mensaje"]


def test_endpoint_health_y_version():
    resp_health = client.get("/health")
    assert resp_health.status_code == 200
    assert resp_health.json()["estado"] == "ok"

    resp_version = client.get("/version")
    assert resp_version.status_code == 200
    assert resp_version.json()["aplicacion"] == "Tienda DevOps"


def test_integracion_compra_con_envio():
    resp = client.post("/compra", json={"precio": 200, "descuento": 25})
    assert resp.status_code == 200
    body = resp.json()
    assert body["subtotal"] == pytest.approx(150.0)
    assert body["iva"] == pytest.approx(24.0)
    assert body["envio"] == pytest.approx(80.0)
    assert body["total"] == pytest.approx(254.0)


def test_integracion_compra_con_envio_gratis():
    resp = client.post("/compra", json={"precio": 1000, "descuento": 10})
    assert resp.status_code == 200
    body = resp.json()
    assert body["subtotal"] == pytest.approx(900.0)
    assert body["envio"] == pytest.approx(0.0)
    assert body["total"] == pytest.approx(1044.0)


def test_integracion_compra_errores_validacion():
    resp_precio = client.post("/compra", json={"precio": -100, "descuento": 10})
    assert resp_precio.status_code == 400
    assert resp_precio.json()["detail"] == "Precio invalido"

    resp_desc = client.post("/compra", json={"precio": 100, "descuento": 120})
    assert resp_desc.status_code == 400
    assert resp_desc.json()["detail"] == "Descuento invalido"


def test_integracion_envio_endpoint():
    resp = client.get("/envio/600")
    assert resp.status_code == 200
    assert resp.json()["envio_gratis"] is True

    resp_err = client.get("/envio/-5")
    assert resp_err.status_code == 400

def test_integracion_traza_header():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert "x-trace-id" in resp.headers
    assert len(resp.headers["x-trace-id"]) == 32


def test_integracion_metricas_prometheus():
    client.post("/compra", json={"precio": 200, "descuento": 25})
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "tienda_http_requests_total" in resp.text
    assert "tienda_compras_total" in resp.text
