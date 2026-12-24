from fastapi.testclient import TestClient

from app.main import app
from app.routes import website_intelligence as website_route


client = TestClient(app)


def test_website_scan_success(monkeypatch):
    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda url: {"valid": True},
    )

    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        lambda url: {
            "status": "success",
            "requested_url": url,
            "final_url": url,
            "http_status": 200,
            "fetched_at": "2026-12-24T10:00:00+00:00",
            "intelligence": {
                "company_name_candidate": "Example Company",
                "page_title": "Example Company",
                "verification_status": "unverified",
                "source_url": url,
            },
            "verification_note": (
                "Extracted information has not been independently verified."
            ),
        },
    )

    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": "https://example.com"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["intelligence"]["company_name_candidate"] == "Example Company"
    assert data["intelligence"]["verification_status"] == "unverified"


def test_website_scan_rejects_unsafe_url(monkeypatch):
    def reject_url(url):
        raise ValueError("Private network addresses are not allowed.")

    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        reject_url,
    )

    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": "http://127.0.0.1"},
    )

    assert response.status_code == 400
    assert "Private network" in response.json()["detail"]


def test_website_scan_handles_fetch_failure(monkeypatch):
    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda url: {"valid": True},
    )

    def failed_scan(url):
        raise ValueError("The website request timed out.")

    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        failed_scan,
    )

    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": "https://example.com"},
    )

    assert response.status_code == 502
    assert "timed out" in response.json()["detail"]


def test_website_scan_requires_url():
    response = client.post(
        "/api/website-intelligence/scan",
        json={},
    )

    assert response.status_code == 422


def test_website_scan_rejects_empty_url():
    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": ""},
    )

    assert response.status_code == 422

def test_website_scan_handles_unexpected_error(monkeypatch):
    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda url: {"valid": True},
    )

    def failed_scan(url):
        raise RuntimeError("Internal database or system details")

    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        failed_scan,
    )

    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": "https://example.com"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The website could not be scanned due to an internal processing error."
    )
    assert "Internal database" not in response.text
