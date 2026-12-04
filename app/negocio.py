TASA_IVA = 0.16
UMBRAL_ENVIO_GRATIS = 500.0
COSTO_ENVIO_ESTANDAR = 80.0


def calcular_precio(precio: float, descuento: float) -> float:
    """Calcula el subtotal aplicando el porcentaje de descuento."""
    if precio < 0:
        raise ValueError("Precio invalido")
    if not 0 <= descuento <= 100:
        raise ValueError("Descuento invalido")
    return round(precio * (1 - descuento / 100), 2)


def calcular_iva(subtotal: float) -> float:
    """Calcula el monto total con IVA (16%)."""
    if subtotal < 0:
        raise ValueError("Subtotal invalido")
    return round(subtotal * (1 + TASA_IVA), 2)


def calcular_envio(subtotal: float) -> float:
    """Regla de negocio: envio gratis si subtotal > 500, de lo contrario 80."""
    if subtotal < 0:
        raise ValueError("Subtotal invalido")
    if subtotal > UMBRAL_ENVIO_GRATIS:
        return 0.0
    return COSTO_ENVIO_ESTANDAR


def calcular_compra_completa(precio: float, descuento: float) -> dict[str, float]:
    """Calcula subtotal, IVA, envio y total final de una compra."""
    subtotal = calcular_precio(precio, descuento)
    total_con_iva = calcular_iva(subtotal)
    iva = round(total_con_iva - subtotal, 2)
    envio = calcular_envio(subtotal)
    total = round(total_con_iva + envio, 2)
    return {
        "subtotal": subtotal,
        "iva": iva,
        "envio": envio,
        "total": total,
    }
