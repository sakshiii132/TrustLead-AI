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

def test_successful_scan_is_saved_to_history(monkeypatch):
    from app.database.db import get_connection

    url = "https://history-persistence-pytest.example.com"

    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda value: {"valid": True},
    )
    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        lambda value: {
            "status": "success",
            "requested_url": value,
            "intelligence": {
                "company_name_candidate": "History Test Company",
                "verification_status": "unverified",
            },
        },
    )

    try:
        response = client.post(
            "/api/website-intelligence/scan",
            json={"url": url},
        )

        assert response.status_code == 200

        history_response = client.get(
            "/api/website-intelligence/history",
            params={"limit": 100},
        )

        assert history_response.status_code == 200

        matching = [
            item for item in history_response.json()["history"]
            if item["requested_url"] == url
        ]

        assert len(matching) == 1
        assert matching[0]["status"] == "completed"
        assert matching[0]["result"]["intelligence"]["company_name_candidate"] == (
            "History Test Company"
        )

    finally:
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM website_scan_history WHERE requested_url = ?",
                (url,),
            )


def test_website_history_returns_newest_records_first(monkeypatch):
    from app.database.db import get_connection

    urls = [
        "https://history-order-first.example.com",
        "https://history-order-second.example.com",
    ]

    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda value: {"valid": True},
    )
    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        lambda value: {
            "status": "success",
            "requested_url": value,
            "intelligence": {},
        },
    )

    try:
        for url in urls:
            response = client.post(
                "/api/website-intelligence/scan",
                json={"url": url},
            )
            assert response.status_code == 200

        history_response = client.get(
            "/api/website-intelligence/history",
            params={"limit": 100},
        )

        assert history_response.status_code == 200

        matching_urls = [
            item["requested_url"]
            for item in history_response.json()["history"]
            if item["requested_url"] in urls
        ]

        assert matching_urls == list(reversed(urls))

    finally:
        with get_connection() as connection:
            for url in urls:
                connection.execute(
                    "DELETE FROM website_scan_history WHERE requested_url = ?",
                    (url,),
                )


def test_unsafe_website_url_is_not_saved_to_history(monkeypatch):
    from app.database.db import get_connection

    url = "http://127.0.0.1"

    def reject_url(value):
        raise ValueError("Private network addresses are not allowed.")

    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        reject_url,
    )

    response = client.post(
        "/api/website-intelligence/scan",
        json={"url": url},
    )

    assert response.status_code == 400

    with get_connection() as connection:
        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM website_scan_history
            WHERE requested_url = ?
            """,
            (url,),
        ).fetchone()[0]

    assert count == 0


def test_website_history_limit_is_capped_at_100():
    response = client.get(
        "/api/website-intelligence/history",
        params={"limit": 1000},
    )

    assert response.status_code == 200
    assert response.json()["total"] <= 100
    assert len(response.json()["history"]) <= 100

def test_restricted_scan_is_saved_to_history(monkeypatch):
    from app.database.db import get_connection

    url = "https://restricted-history-pytest.example.com"

    monkeypatch.setattr(
        website_route,
        "validate_public_url",
        lambda value: {"valid": True},
    )
    monkeypatch.setattr(
        website_route,
        "scan_public_website",
        lambda value: {
            "status": "restricted",
            "access_status": "access_forbidden",
            "restriction_detected": True,
            "requested_url": value,
            "final_url": value,
            "http_status": 403,
            "intelligence": None,
            "verification_note": (
                "No company information was extracted because "
                "the website restricts automated access."
            ),
        },
    )

    try:
        response = client.post(
            "/api/website-intelligence/scan",
            json={"url": url},
        )

        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "restricted"
        assert data["access_status"] == "access_forbidden"
        assert data["restriction_detected"] is True
        assert data["intelligence"] is None

        history_response = client.get(
            "/api/website-intelligence/history",
            params={"limit": 100},
        )

        assert history_response.status_code == 200

        matching = [
            item for item in history_response.json()["history"]
            if item["requested_url"] == url
        ]

        assert len(matching) == 1
        assert matching[0]["status"] == "restricted"
        assert matching[0]["result"]["access_status"] == "access_forbidden"

    finally:
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM website_scan_history WHERE requested_url = ?",
                (url,),
            )
