from datetime import datetime, timezone

from fastapi.testclient import TestClient

from tests.conftest import create_ticket


def test_create_ticket_sets_tracking_number_and_initial_status(
    client: TestClient, citizen_headers
):
    ticket = create_ticket(client, citizen_headers)

    year = datetime.now(timezone.utc).year
    assert ticket["tracking_number"] == f"PQRS-{year}-000001"
    assert ticket["status"] == "submitted"


def test_create_ticket_ignores_owner_and_status_sent_by_the_client(
    client: TestClient, citizen_headers, other_citizen_headers
):
    create_ticket(client, citizen_headers, citizen_id=2, status="closed")

    others = client.get("/tickets", headers=other_citizen_headers).json()
    own = client.get("/tickets", headers=citizen_headers).json()

    assert others == []
    assert len(own) == 1
    assert own[0]["status"] == "submitted"


def test_create_ticket_validates_type_and_subject(client: TestClient, citizen_headers):
    response = client.post(
        "/tickets",
        headers=citizen_headers,
        json={"type": "request", "subject": "Hi", "description": "A long enough description."},
    )

    assert response.status_code == 422
    fields_with_errors = {error["loc"][-1] for error in response.json()["detail"]}
    assert fields_with_errors == {"type", "subject"}


def test_create_ticket_without_token_returns_401(client: TestClient):
    response = client.post("/tickets", json={})

    assert response.status_code == 401


def test_list_returns_only_own_tickets_newest_first(
    client: TestClient, citizen_headers, other_citizen_headers
):
    first = create_ticket(client, citizen_headers, subject="First ticket")
    second = create_ticket(client, citizen_headers, subject="Second ticket")
    create_ticket(client, other_citizen_headers, subject="Beto's ticket")

    response = client.get("/tickets", headers=citizen_headers)

    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == [second["id"], first["id"]]


def test_get_own_ticket_detail(client: TestClient, citizen_headers):
    ticket = create_ticket(client, citizen_headers)

    response = client.get(f"/tickets/{ticket['id']}", headers=citizen_headers)

    assert response.status_code == 200
    assert response.json()["tracking_number"] == ticket["tracking_number"]
    assert response.json()["replies"] == []


def test_someone_elses_ticket_looks_the_same_as_a_missing_one(
    client: TestClient, citizen_headers, other_citizen_headers
):
    ticket = create_ticket(client, citizen_headers)

    someone_elses = client.get(f"/tickets/{ticket['id']}", headers=other_citizen_headers)
    missing = client.get("/tickets/999999", headers=other_citizen_headers)

    assert someone_elses.status_code == missing.status_code == 404
    assert someone_elses.json() == missing.json()
