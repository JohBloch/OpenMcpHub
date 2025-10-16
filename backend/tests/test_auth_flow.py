from fastapi.testclient import TestClient
import os
from uuid import uuid4

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
from main import app  # noqa: E402

client = TestClient(app)


def test_auth_setup_and_login():
    # Status should show setup required on first run
    status = client.get("/api/v1/auth/status")
    assert status.status_code == 200
    if status.json().get("setup_required"):
        u = f"admin-{uuid4().hex[:6]}"
        setup = client.post("/api/v1/auth/setup", json={"username": u, "password": "secret123"})
        assert setup.status_code == 200
        login = client.post("/api/v1/auth/login", json={"username": u, "password": "secret123"})
        assert login.status_code == 200
        token = login.json()["token"]
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
