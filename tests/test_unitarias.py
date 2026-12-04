import pytest

from app.negocio import calcular_envio, calcular_iva, calcular_precio


def test_calcular_precio_con_descuento():
    assert calcular_precio(200, 25) == pytest.approx(150.0)


def test_calcular_precio_sin_descuento():
    assert calcular_precio(500, 0) == pytest.approx(500.0)


def test_calcular_precio_negativo_lanza_error():
    with pytest.raises(ValueError, match="Precio invalido"):
        calcular_precio(-10, 5)


def test_calcular_descuento_invalido_lanza_error():
    with pytest.raises(ValueError, match="Descuento invalido"):
        calcular_precio(500, 150)


def test_calcular_iva():
    assert calcular_iva(100) == pytest.approx(116.0)
    assert calcular_iva(150) == pytest.approx(174.0)


def test_calcular_iva_subtotal_negativo():
    with pytest.raises(ValueError, match="Subtotal invalido"):
        calcular_iva(-1)


def test_calcular_envio_basico():
    assert calcular_envio(300) == pytest.approx(80.0)
    assert calcular_envio(600) == pytest.approx(0.0)
