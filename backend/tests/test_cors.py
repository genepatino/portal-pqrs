from fastapi.testclient import TestClient

# A preflight is the OPTIONS request a browser sends before a cross-origin POST.
PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization, content-type",
}


def test_preflight_from_allowed_origin(client: TestClient):
    response = client.options(
        "/tickets", headers={"Origin": "http://localhost:5173", **PREFLIGHT}
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_preflight_from_disallowed_origin(client: TestClient):
    response = client.options(
        "/tickets", headers={"Origin": "https://malicious-site.com", **PREFLIGHT}
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
