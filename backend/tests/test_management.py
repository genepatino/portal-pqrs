import pytest
from fastapi.testclient import TestClient

from tests.conftest import create_ticket


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/management/tickets"),
        ("patch", "/management/tickets/1/status"),
        ("post", "/management/tickets/1/replies"),
    ],
)
def test_citizen_cannot_access_management(client: TestClient, citizen_headers, method, path):
    response = client.request(method, path, headers=citizen_headers, json={})

    assert response.status_code == 403


def test_officer_sees_every_ticket_with_its_citizen(
    client: TestClient, citizen_headers, other_citizen_headers, officer_headers
):
    create_ticket(client, citizen_headers)
    create_ticket(client, other_citizen_headers)

    response = client.get("/management/tickets", headers=officer_headers)

    assert response.status_code == 200
    names = {t["citizen"]["name"] for t in response.json()}
    assert names == {"Ana Citizen", "Beto Citizen"}


def test_filter_by_type_and_status(client: TestClient, citizen_headers, officer_headers):
    complaint = create_ticket(client, citizen_headers, type="complaint")
    create_ticket(client, citizen_headers, type="claim")
    client.patch(
        f"/management/tickets/{complaint['id']}/status",
        headers=officer_headers,
        json={"status": "in_progress"},
    )

    by_type = client.get("/management/tickets?type=claim", headers=officer_headers)
    by_status = client.get("/management/tickets?status=in_progress", headers=officer_headers)

    assert [t["type"] for t in by_type.json()] == ["claim"]
    assert [t["id"] for t in by_status.json()] == [complaint["id"]]


def test_filter_with_invalid_value_returns_422(client: TestClient, officer_headers):
    response = client.get("/management/tickets?status=pending", headers=officer_headers)

    assert response.status_code == 422


def test_updating_status_assigns_the_officer(
    client: TestClient, citizen_headers, officer_headers
):
    ticket = create_ticket(client, citizen_headers)

    response = client.patch(
        f"/management/tickets/{ticket['id']}/status",
        headers=officer_headers,
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["officer"]["name"] == "Fabio Officer"
    assert response.json()["updated_at"] > ticket["updated_at"]


def test_updating_status_of_missing_ticket_returns_404(client: TestClient, officer_headers):
    response = client.patch(
        "/management/tickets/999999/status",
        headers=officer_headers,
        json={"status": "closed"},
    )

    assert response.status_code == 404


def test_reply_marks_ticket_answered_and_citizen_sees_replies_in_order(
    client: TestClient, citizen_headers, officer_headers
):
    ticket = create_ticket(client, citizen_headers)
    url = f"/management/tickets/{ticket['id']}/replies"

    first = client.post(url, headers=officer_headers, json={"message": "We received your complaint."})
    client.post(url, headers=officer_headers, json={"message": "It has been resolved."})
    detail = client.get(f"/tickets/{ticket['id']}", headers=citizen_headers).json()

    assert first.status_code == 201
    assert first.json()["author"]["name"] == "Fabio Officer"
    assert detail["status"] == "answered"
    assert [r["message"] for r in detail["replies"]] == [
        "We received your complaint.",
        "It has been resolved.",
    ]


def test_cannot_reply_to_a_closed_ticket(client: TestClient, citizen_headers, officer_headers):
    ticket = create_ticket(client, citizen_headers)
    client.patch(
        f"/management/tickets/{ticket['id']}/status",
        headers=officer_headers,
        json={"status": "closed"},
    )

    response = client.post(
        f"/management/tickets/{ticket['id']}/replies",
        headers=officer_headers,
        json={"message": "A message after closing."},
    )

    assert response.status_code == 409
