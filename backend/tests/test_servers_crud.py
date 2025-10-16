from fastapi.testclient import TestClient
import os
from uuid import uuid4

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
from main import app  # noqa: E402

client = TestClient(app)


def test_seed_and_list():
    # seed
    r = client.post("/api/v1/servers/seed")
    assert r.status_code == 200
    # list
    r2 = client.get("/api/v1/servers")
    assert r2.status_code == 200
    data = r2.json()
    assert isinstance(data, list)


def test_create_update_delete_server():
    unique_name = f"test-{uuid4().hex[:8]}"
    create_resp = client.post("/api/v1/servers", json={"name": unique_name, "server_type": "FILE"})
    assert create_resp.status_code == 200
    server_id = create_resp.json()["id"]

    upd = client.put(f"/api/v1/servers/{server_id}", json={"description": "updated"})
    assert upd.status_code == 200

    dele = client.delete(f"/api/v1/servers/{server_id}")
    assert dele.status_code == 200
