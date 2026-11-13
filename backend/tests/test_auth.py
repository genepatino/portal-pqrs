from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import Usuario
from tests.conftest import SesionPruebas

DATOS_REGISTRO = {"nombre": "Ana Ciudadana", "email": "Ana@Test.co", "password": "clave12345"}


def test_registro_crea_ciudadano(cliente: TestClient):
    respuesta = cliente.post("/auth/registro", json=DATOS_REGISTRO)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["email"] == "ana@test.co"
    assert datos["rol"] == "ciudadano"
    assert "password" not in datos
    assert "password_hash" not in datos


def test_registro_guarda_la_contraseña_con_hash(cliente: TestClient):
    cliente.post("/auth/registro", json=DATOS_REGISTRO)

    with SesionPruebas() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == "ana@test.co"))

    assert usuario.password_hash != "clave12345"
    assert usuario.password_hash.startswith("$argon2id$")


def test_registro_rechaza_email_repetido_sin_importar_mayusculas(cliente: TestClient):
    cliente.post("/auth/registro", json=DATOS_REGISTRO)

    respuesta = cliente.post("/auth/registro", json={**DATOS_REGISTRO, "email": "ana@test.co"})

    assert respuesta.status_code == 409


def test_registro_valida_los_datos(cliente: TestClient):
    respuesta = cliente.post(
        "/auth/registro",
        json={"nombre": "A", "email": "no-es-email", "password": "123"},
    )

    assert respuesta.status_code == 422
    campos_con_error = {error["loc"][-1] for error in respuesta.json()["detail"]}
    assert campos_con_error == {"nombre", "email", "password"}


def test_registro_ignora_el_rol_enviado(cliente: TestClient):
    respuesta = cliente.post("/auth/registro", json={**DATOS_REGISTRO, "rol": "funcionario"})

    assert respuesta.json()["rol"] == "ciudadano"


def test_login_devuelve_token(cliente: TestClient):
    cliente.post("/auth/registro", json=DATOS_REGISTRO)

    respuesta = cliente.post(
        "/auth/login", data={"username": "ANA@test.co", "password": "clave12345"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["token_type"] == "bearer"
    assert respuesta.json()["access_token"].count(".") == 2


def test_login_con_credenciales_incorrectas_no_revela_cual_fallo(cliente: TestClient):
    cliente.post("/auth/registro", json=DATOS_REGISTRO)

    clave_mala = cliente.post(
        "/auth/login", data={"username": "ana@test.co", "password": "otraclave"}
    )
    email_inexistente = cliente.post(
        "/auth/login", data={"username": "nadie@test.co", "password": "clave12345"}
    )

    assert clave_mala.status_code == email_inexistente.status_code == 401
    assert clave_mala.json() == email_inexistente.json()


def test_yo_devuelve_el_usuario_del_token(cliente: TestClient, headers_ciudadano):
    respuesta = cliente.get("/auth/yo", headers=headers_ciudadano)

    assert respuesta.status_code == 200
    assert respuesta.json()["email"] == "ana@test.co"


def test_yo_sin_token_responde_401(cliente: TestClient):
    respuesta = cliente.get("/auth/yo")

    assert respuesta.status_code == 401


def test_yo_con_token_invalido_responde_401(cliente: TestClient):
    respuesta = cliente.get("/auth/yo", headers={"Authorization": "Bearer hola123"})

    assert respuesta.status_code == 401
