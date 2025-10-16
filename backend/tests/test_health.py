from fastapi.testclient import TestClient
import os

# Ensure local env DB URL is harmless for tests
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

from main import app  # noqa: E402

client = TestClient(app)

def test_health_root():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_health_v1():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"