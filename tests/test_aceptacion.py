import pytest
from fastapi.testclient import TestClient

from app.api import app
from app.negocio import calcular_envio

client = TestClient(app)


@pytest.mark.parametrize(
    "subtotal,envio_esperado",
    [
        (300, 80.0),
        (499, 80.0),
        (500, 80.0),
        (500.01, 0.0),
        (600, 0.0),
    ],
)
def test_criterio_aceptacion_reglas_envio(subtotal, envio_esperado):
    assert calcular_envio(subtotal) == pytest.approx(envio_esperado)


def test_criterio_aceptacion_subtotal_negativo():
    with pytest.raises(ValueError):
        calcular_envio(-100)


def test_criterio_aceptacion_compra_cliente_envio_gratis():
    """Dado un cliente que compra $1000 con 10% descuento (subtotal $900 > $500),
    entonces el envio debe ser gratis ($0) y aplicarse 16% de IVA."""
    resp = client.post("/compra", json={"precio": 1000, "descuento": 10})
    assert resp.status_code == 200
    assert resp.json() == {
        "subtotal": 900.0,
        "iva": 144.0,
        "envio": 0.0,
        "total": 1044.0,
    }
