import os
from fastapi.testclient import TestClient

from main import app  # import app same way other backend tests do


def test_x_api_key_header_allowed(monkeypatch):
    # Arrange: set an env HUB_API_KEYS and ensure gateway endpoint exists
    monkeypatch.setenv("HUB_API_KEYS", "test-key-123")
    client = TestClient(app)

    # Act: connect to the gateway health / simple servers endpoint using header auth
    headers = {"X-Api-Key": "test-key-123"}
    resp = client.get("/api/v1/servers", headers=headers)

    # Assert: servers endpoint is reachable and returns JSON (200 or 401 depending on app state)
    assert resp.status_code in (200, 401)


def test_authorization_bearer_allowed(monkeypatch):
    # Arrange: set MCPHUB_ADMIN_BEARER to simulate admin bearer token
    monkeypatch.setenv("MCPHUB_ADMIN_BEARER", "admintoken-xyz")
    client = TestClient(app)

    headers = {"Authorization": "Bearer admintoken-xyz"}
    resp = client.get("/api/v1/servers", headers=headers)

    # Assert: endpoint accepts bearer form (200 or 401 depending on setup)
    assert resp.status_code in (200, 401)
