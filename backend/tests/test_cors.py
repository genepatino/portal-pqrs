from fastapi.testclient import TestClient

PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization, content-type",
}


def test_preflight_desde_origen_permitido(cliente: TestClient):
    respuesta = cliente.options(
        "/solicitudes", headers={"Origin": "http://localhost:5173", **PREFLIGHT}
    )

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_preflight_desde_origen_no_permitido(cliente: TestClient):
    respuesta = cliente.options(
        "/solicitudes", headers={"Origin": "https://sitio-malicioso.com", **PREFLIGHT}
    )

    assert respuesta.status_code == 400
    assert "access-control-allow-origin" not in respuesta.headers
