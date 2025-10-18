import os
from fastapi.testclient import TestClient
import pytest

# Ensure a safe local test DB
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

from main import app  # noqa: E402

client = TestClient(app)


@pytest.fixture
def patch_find_emails(monkeypatch):
    """Helper to patch QaService.find_emails_for_name with custom return values."""
    from services.qa_service import QaService

    def _apply(results, searched=None, errors=None):
        if searched is None:
            searched = []
        if errors is None:
            errors = []

        def fake_find_emails(session, db_servers, name, limit=5):
            return results, searched, errors

        monkeypatch.setattr(QaService, "find_emails_for_name", staticmethod(fake_find_emails))

    return _apply


def test_ask_email_lookup_success(patch_find_emails):
    # Arrange
    patch_find_emails(
        results=[{
            "server": "postgres-local",
            "table": "contacts",
            "email": "ole@example.com",
            "name": "Ole Jensen",
        }],
        searched=["postgres-local"],
        errors=[],
    )

    # Act
    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles email?"})

    # Assert
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True
    assert any(a.get("email") == "ole@example.com" for a in data.get("answers", []))
    assert "ole@example.com" in data.get("answer_text", "").lower()
    assert data.get("searched_servers") == ["postgres-local"]


def test_ask_email_length_success(patch_find_emails):
    # Arrange (email length for 'ole@example.com' is 15)
    patch_find_emails(
        results=[{
            "server": "postgres-local",
            "table": "contacts",
            "email": "ole@example.com",
            "name": "Ole Jensen",
        }],
        searched=["postgres-local"],
        errors=[],
    )

    # Act
    r = client.post("/api/v1/ask", json={"question": "Hvor langt er Oles email?"})

    # Assert
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True
    # Check the answer_text mentions the numeric length
    assert "15" in data.get("answer_text", "")


def test_ask_unsupported_question():
    r = client.post("/api/v1/ask", json={"question": "Hvad er vejret?"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is False
    assert "Unsupported" in data.get("reason", "")


def test_ask_no_matches(patch_find_emails):
    # Arrange: no matches returned from DB scan
    patch_find_emails(results=[], searched=["postgres-local"], errors=[])

    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles email?"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is False
    assert data.get("answers") == []
    assert data.get("reason") == "No matches found"


def test_ask_email_lookup_without_question_mark(patch_find_emails):
    patch_find_emails(
        results=[{
            "server": "postgres-local",
            "table": "contacts",
            "email": "ole@example.com",
            "name": "Ole Jensen",
        }],
        searched=["postgres-local"],
        errors=[],
    )
    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles email"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True


def test_ask_email_lookup_with_e_dash_mail(patch_find_emails):
    patch_find_emails(
        results=[{
            "server": "postgres-local",
            "table": "contacts",
            "email": "ole@example.com",
            "name": "Ole Jensen",
        }],
        searched=["postgres-local"],
        errors=[],
    )
    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles e-mail"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True


def test_ask_email_lookup_with_mailadresse(patch_find_emails):
    patch_find_emails(
        results=[{
            "server": "postgres-local",
            "table": "contacts",
            "email": "ole@example.com",
            "name": "Ole Jensen",
        }],
        searched=["postgres-local"],
        errors=[],
    )
    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles mailadresse"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True


def test_ask_phone_lookup_generic(monkeypatch):
    from services.qa_service import QaService
    # Monkeypatch generic handler's scan by intercepting QaService.find_emails_for_name so it doesn't run
    # and instead simulate GenericQaHandler path by patching its method directly
    from qa.handlers.generic import GenericQaHandler

    def fake_scan(session, db_servers, name, attribute, attr_info, limit):
        return ([{"server": "postgres-local", "table": "contacts", attribute: "+45 12 34 56 78", "name": f"{name} Jensen"}], ["postgres-local"], [])

    monkeypatch.setattr(GenericQaHandler, "_generic_attribute_scan", staticmethod(fake_scan))

    r = client.post("/api/v1/ask", json={"question": "Hvad er Oles telefonnummer"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] is True
    assert data.get("attribute") == "phone"
