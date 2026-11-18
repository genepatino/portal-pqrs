from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models import Rol, Usuario

# Misma URL que desarrollo, pero con la base de datos pqrs_test.
URL_PRUEBAS = make_url(settings.database_url).set(database="pqrs_test")

engine_pruebas = create_engine(URL_PRUEBAS)
SesionPruebas = sessionmaker(bind=engine_pruebas, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def crear_tablas():
    Base.metadata.create_all(engine_pruebas)
    yield
    Base.metadata.drop_all(engine_pruebas)
    engine_pruebas.dispose()


@pytest.fixture(autouse=True)
def limpiar_tablas():
    yield
    tablas = ", ".join(tabla.name for tabla in Base.metadata.sorted_tables)
    with engine_pruebas.begin() as conn:
        conn.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))


def get_db_pruebas() -> Generator[Session, None, None]:
    db = SesionPruebas()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def cliente() -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = get_db_pruebas
    with TestClient(app) as cliente_http:
        yield cliente_http
    app.dependency_overrides.clear()


def registrar_y_autenticar(
    cliente: TestClient, nombre: str, email: str, password: str = "clave12345"
) -> dict[str, str]:
    cliente.post(
        "/auth/registro",
        json={"nombre": nombre, "email": email, "password": password},
    )
    respuesta = cliente.post("/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


def crear_solicitud(cliente: TestClient, headers: dict[str, str], **cambios) -> dict:
    datos = {
        "tipo": "queja",
        "asunto": "Demora en la atención",
        "descripcion": "Llevo dos semanas esperando una respuesta.",
        **cambios,
    }
    respuesta = cliente.post("/solicitudes", headers=headers, json=datos)
    assert respuesta.status_code == 201
    return respuesta.json()


@pytest.fixture
def headers_ciudadano(cliente: TestClient) -> dict[str, str]:
    return registrar_y_autenticar(cliente, "Ana Ciudadana", "ana@test.co")


@pytest.fixture
def headers_otro_ciudadano(cliente: TestClient) -> dict[str, str]:
    return registrar_y_autenticar(cliente, "Beto Ciudadano", "beto@test.co")


@pytest.fixture
def headers_funcionario(cliente: TestClient) -> dict[str, str]:
    headers = registrar_y_autenticar(cliente, "Fabio Funcionario", "fabio@test.co")
    with SesionPruebas() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == "fabio@test.co"))
        usuario.rol = Rol.funcionario
        db.commit()
    return headers
