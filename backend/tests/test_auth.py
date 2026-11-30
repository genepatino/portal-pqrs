from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import User
from tests.conftest import TestSession

REGISTER_DATA = {"name": "Ana Citizen", "email": "Ana@Test.co", "password": "password123"}


def test_register_creates_a_citizen(client: TestClient):
    response = client.post("/auth/register", json=REGISTER_DATA)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "ana@test.co"
    assert data["role"] == "citizen"
    assert "password" not in data
    assert "password_hash" not in data


def test_register_stores_a_password_hash(client: TestClient):
    client.post("/auth/register", json=REGISTER_DATA)

    with TestSession() as db:
        user = db.scalar(select(User).where(User.email == "ana@test.co"))

    assert user.password_hash != "password123"
    assert user.password_hash.startswith("$argon2id$")


def test_register_rejects_duplicate_email_ignoring_case(client: TestClient):
    client.post("/auth/register", json=REGISTER_DATA)

    response = client.post("/auth/register", json={**REGISTER_DATA, "email": "ana@test.co"})

    assert response.status_code == 409


def test_register_validates_the_data(client: TestClient):
    response = client.post(
        "/auth/register",
        json={"name": "A", "email": "not-an-email", "password": "123"},
    )

    assert response.status_code == 422
    fields_with_errors = {error["loc"][-1] for error in response.json()["detail"]}
    assert fields_with_errors == {"name", "email", "password"}


def test_register_ignores_the_role_sent_by_the_client(client: TestClient):
    response = client.post("/auth/register", json={**REGISTER_DATA, "role": "officer"})

    assert response.json()["role"] == "citizen"


def test_login_returns_a_token(client: TestClient):
    client.post("/auth/register", json=REGISTER_DATA)

    response = client.post(
        "/auth/login", data={"username": "ANA@test.co", "password": "password123"}
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    # A JWT has three parts separated by dots: header.payload.signature
    assert response.json()["access_token"].count(".") == 2


def test_login_failure_does_not_reveal_which_field_was_wrong(client: TestClient):
    client.post("/auth/register", json=REGISTER_DATA)

    wrong_password = client.post(
        "/auth/login", data={"username": "ana@test.co", "password": "otherpassword"}
    )
    unknown_email = client.post(
        "/auth/login", data={"username": "nobody@test.co", "password": "password123"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_returns_the_user_from_the_token(client: TestClient, citizen_headers):
    response = client.get("/auth/me", headers=citizen_headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ana@test.co"


def test_me_without_token_returns_401(client: TestClient):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(client: TestClient):
    response = client.get("/auth/me", headers={"Authorization": "Bearer hello123"})

    assert response.status_code == 401
