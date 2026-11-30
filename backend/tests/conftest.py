from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models import Role, User

# Same server and credentials as development, but a separate database: pqrs_test.
TEST_DATABASE_URL = make_url(settings.database_url).set(database="pqrs_test")

test_engine = create_engine(TEST_DATABASE_URL)
TestSession = sessionmaker(bind=test_engine, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    """Create the tables once for the whole test run and drop them at the end."""
    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty every table after each test so tests never depend on each other."""
    yield
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with test_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


def get_test_db() -> Generator[Session, None, None]:
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    # Every endpoint that depends on get_db receives the test database instead.
    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient, name: str, email: str, password: str = "password123"
) -> dict[str, str]:
    """Register a user and return the Authorization header with their token."""
    client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    response = client.post("/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_ticket(client: TestClient, headers: dict[str, str], **overrides) -> dict:
    """Create a valid ticket; keyword arguments replace any of the default fields."""
    data = {
        "type": "complaint",
        "subject": "Slow customer service",
        "description": "I have been waiting two weeks for an answer.",
        **overrides,
    }
    response = client.post("/tickets", headers=headers, json=data)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def citizen_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(client, "Ana Citizen", "ana@test.co")


@pytest.fixture
def other_citizen_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(client, "Beto Citizen", "beto@test.co")


@pytest.fixture
def officer_headers(client: TestClient) -> dict[str, str]:
    headers = register_and_login(client, "Fabio Officer", "fabio@test.co")
    # The API never creates officers, so the test promotes the user directly in the database.
    with TestSession() as db:
        user = db.scalar(select(User).where(User.email == "fabio@test.co"))
        user.role = Role.officer
        db.commit()
    return headers
