import socket
import subprocess
import sys
import time

import httpx
import pytest


def _obtener_puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_sistema_flujo_completo_http():
    puerto = _obtener_puerto_libre()
    base_url = f"http://127.0.0.1:{puerto}"

    proceso = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(puerto),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        listo = False
        for _ in range(30):
            try:
                r = httpx.get(f"{base_url}/health", timeout=1.0)
                if r.status_code == 200:
                    listo = True
                    break
            except httpx.HTTPError:
                time.sleep(0.25)

        assert listo, "El servidor Uvicorn no arranco a tiempo"

        # Flujo real de un usuario consultando version, envio y compra
        r_ver = httpx.get(f"{base_url}/version", timeout=3.0)
        assert r_ver.status_code == 200

        r_compra = httpx.post(
            f"{base_url}/compra",
            json={"precio": 200, "descuento": 25},
            timeout=3.0,
        )
        assert r_compra.status_code == 200
        datos = r_compra.json()
        assert datos["subtotal"] == pytest.approx(150.0)
        assert datos["total"] == pytest.approx(254.0)
    finally:
        proceso.terminate()
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proceso.kill()
