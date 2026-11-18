from datetime import datetime, timezone

from fastapi.testclient import TestClient

from tests.conftest import crear_solicitud


def test_crear_solicitud_genera_radicado_y_estado_inicial(cliente: TestClient, headers_ciudadano):
    solicitud = crear_solicitud(cliente, headers_ciudadano)

    año = datetime.now(timezone.utc).year
    assert solicitud["radicado"] == f"PQRS-{año}-000001"
    assert solicitud["estado"] == "radicada"


def test_crear_solicitud_ignora_dueño_y_estado_enviados(
    cliente: TestClient, headers_ciudadano, headers_otro_ciudadano
):
    crear_solicitud(cliente, headers_ciudadano, ciudadano_id=2, estado="cerrada")

    del_otro = cliente.get("/solicitudes", headers=headers_otro_ciudadano).json()
    propias = cliente.get("/solicitudes", headers=headers_ciudadano).json()

    assert del_otro == []
    assert len(propias) == 1
    assert propias[0]["estado"] == "radicada"


def test_crear_solicitud_valida_tipo_y_asunto(cliente: TestClient, headers_ciudadano):
    respuesta = cliente.post(
        "/solicitudes",
        headers=headers_ciudadano,
        json={"tipo": "reclamacion", "asunto": "Hola", "descripcion": "Descripción suficiente."},
    )

    assert respuesta.status_code == 422
    campos_con_error = {error["loc"][-1] for error in respuesta.json()["detail"]}
    assert campos_con_error == {"tipo", "asunto"}


def test_crear_solicitud_sin_token_responde_401(cliente: TestClient):
    respuesta = cliente.post("/solicitudes", json={})

    assert respuesta.status_code == 401


def test_listar_devuelve_solo_las_propias_mas_recientes_primero(
    cliente: TestClient, headers_ciudadano, headers_otro_ciudadano
):
    primera = crear_solicitud(cliente, headers_ciudadano, asunto="Primera solicitud")
    segunda = crear_solicitud(cliente, headers_ciudadano, asunto="Segunda solicitud")
    crear_solicitud(cliente, headers_otro_ciudadano, asunto="Solicitud de Beto")

    respuesta = cliente.get("/solicitudes", headers=headers_ciudadano)

    assert respuesta.status_code == 200
    assert [s["id"] for s in respuesta.json()] == [segunda["id"], primera["id"]]


def test_ver_detalle_de_una_solicitud_propia(cliente: TestClient, headers_ciudadano):
    solicitud = crear_solicitud(cliente, headers_ciudadano)

    respuesta = cliente.get(f"/solicitudes/{solicitud['id']}", headers=headers_ciudadano)

    assert respuesta.status_code == 200
    assert respuesta.json()["radicado"] == solicitud["radicado"]
    assert respuesta.json()["respuestas"] == []


def test_ver_solicitud_ajena_responde_igual_que_una_inexistente(
    cliente: TestClient, headers_ciudadano, headers_otro_ciudadano
):
    solicitud = crear_solicitud(cliente, headers_ciudadano)

    ajena = cliente.get(f"/solicitudes/{solicitud['id']}", headers=headers_otro_ciudadano)
    inexistente = cliente.get("/solicitudes/999999", headers=headers_otro_ciudadano)

    assert ajena.status_code == inexistente.status_code == 404
    assert ajena.json() == inexistente.json()
