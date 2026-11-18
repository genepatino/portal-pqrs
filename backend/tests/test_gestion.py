import pytest
from fastapi.testclient import TestClient

from tests.conftest import crear_solicitud


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("get", "/gestion/solicitudes"),
        ("patch", "/gestion/solicitudes/1/estado"),
        ("post", "/gestion/solicitudes/1/respuestas"),
    ],
)
def test_ciudadano_no_puede_entrar_a_gestion(
    cliente: TestClient, headers_ciudadano, metodo, ruta
):
    respuesta = cliente.request(metodo, ruta, headers=headers_ciudadano, json={})

    assert respuesta.status_code == 403


def test_funcionario_ve_todas_las_solicitudes_con_su_ciudadano(
    cliente: TestClient, headers_ciudadano, headers_otro_ciudadano, headers_funcionario
):
    crear_solicitud(cliente, headers_ciudadano)
    crear_solicitud(cliente, headers_otro_ciudadano)

    respuesta = cliente.get("/gestion/solicitudes", headers=headers_funcionario)

    assert respuesta.status_code == 200
    nombres = {s["ciudadano"]["nombre"] for s in respuesta.json()}
    assert nombres == {"Ana Ciudadana", "Beto Ciudadano"}


def test_filtrar_por_tipo_y_estado(cliente: TestClient, headers_ciudadano, headers_funcionario):
    queja = crear_solicitud(cliente, headers_ciudadano, tipo="queja")
    crear_solicitud(cliente, headers_ciudadano, tipo="reclamo")
    cliente.patch(
        f"/gestion/solicitudes/{queja['id']}/estado",
        headers=headers_funcionario,
        json={"estado": "en_tramite"},
    )

    por_tipo = cliente.get("/gestion/solicitudes?tipo=reclamo", headers=headers_funcionario)
    por_estado = cliente.get("/gestion/solicitudes?estado=en_tramite", headers=headers_funcionario)

    assert [s["tipo"] for s in por_tipo.json()] == ["reclamo"]
    assert [s["id"] for s in por_estado.json()] == [queja["id"]]


def test_filtro_con_valor_invalido_responde_422(cliente: TestClient, headers_funcionario):
    respuesta = cliente.get("/gestion/solicitudes?estado=pendiente", headers=headers_funcionario)

    assert respuesta.status_code == 422


def test_cambiar_estado_asigna_al_funcionario(
    cliente: TestClient, headers_ciudadano, headers_funcionario
):
    solicitud = crear_solicitud(cliente, headers_ciudadano)

    respuesta = cliente.patch(
        f"/gestion/solicitudes/{solicitud['id']}/estado",
        headers=headers_funcionario,
        json={"estado": "en_tramite"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "en_tramite"
    assert respuesta.json()["funcionario"]["nombre"] == "Fabio Funcionario"
    assert respuesta.json()["actualizado_en"] > solicitud["actualizado_en"]


def test_cambiar_estado_de_solicitud_inexistente_responde_404(
    cliente: TestClient, headers_funcionario
):
    respuesta = cliente.patch(
        "/gestion/solicitudes/999999/estado",
        headers=headers_funcionario,
        json={"estado": "cerrada"},
    )

    assert respuesta.status_code == 404


def test_responder_marca_respondida_y_el_ciudadano_ve_las_respuestas_en_orden(
    cliente: TestClient, headers_ciudadano, headers_funcionario
):
    solicitud = crear_solicitud(cliente, headers_ciudadano)
    url = f"/gestion/solicitudes/{solicitud['id']}/respuestas"

    primera = cliente.post(url, headers=headers_funcionario, json={"mensaje": "Recibimos su queja."})
    cliente.post(url, headers=headers_funcionario, json={"mensaje": "Ya quedó resuelta."})
    detalle = cliente.get(f"/solicitudes/{solicitud['id']}", headers=headers_ciudadano).json()

    assert primera.status_code == 201
    assert primera.json()["autor"]["nombre"] == "Fabio Funcionario"
    assert detalle["estado"] == "respondida"
    assert [r["mensaje"] for r in detalle["respuestas"]] == [
        "Recibimos su queja.",
        "Ya quedó resuelta.",
    ]


def test_no_se_puede_responder_una_solicitud_cerrada(
    cliente: TestClient, headers_ciudadano, headers_funcionario
):
    solicitud = crear_solicitud(cliente, headers_ciudadano)
    cliente.patch(
        f"/gestion/solicitudes/{solicitud['id']}/estado",
        headers=headers_funcionario,
        json={"estado": "cerrada"},
    )

    respuesta = cliente.post(
        f"/gestion/solicitudes/{solicitud['id']}/respuestas",
        headers=headers_funcionario,
        json={"mensaje": "Un mensaje después de cerrar."},
    )

    assert respuesta.status_code == 409
