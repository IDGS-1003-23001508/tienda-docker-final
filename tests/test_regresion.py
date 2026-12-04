import pytest
from fastapi.testclient import TestClient

from app.api import app
from app.negocio import calcular_precio

client = TestClient(app)


@pytest.mark.parametrize(
    "precio,descuento,esperado",
    [
        (200, 25, 150.0),
        (500, 0, 500.0),
        (100, 100, 0.0),
        (300, 10, 270.0),
    ],
)
def test_regresion_calculo_descuentos_existentes(precio, descuento, esperado):
    assert calcular_precio(precio, descuento) == pytest.approx(esperado)


def test_regresion_contrato_json_compra():
    resp = client.post("/compra", json={"precio": 100, "descuento": 10})
    assert resp.status_code == 200
    assert set(resp.json().keys()) == {"subtotal", "iva", "envio", "total"}


def test_regresion_contrato_json_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert set(resp.json().keys()) == {"estado", "version", "slot"}
