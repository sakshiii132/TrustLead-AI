import pytest
from app.services import website_intelligence as website

from app.services.website_intelligence import (
    extract_website_intelligence,
)


def test_extracts_company_information():
    html = """
    <html>
        <head>
            <title>Acme Technologies</title>
            <meta name="description"
                  content="Business software solutions">
            <meta property="og:site_name"
                  content="Acme Technologies">
        </head>
        <body>
            <h1>Welcome to Acme</h1>
            <h2>About Our Company</h2>

            <p>
                Contact us at contact@acme.com
                for more information.
            </p>

            <p>Phone: +91 9876543210</p>

            <a href="https://www.linkedin.com/company/acme">
                LinkedIn
            </a>

            <a href="https://www.youtube.com/@acme">
                YouTube
            </a>
        </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://acme.com",
    )

    assert result["company_name_candidate"] == "Acme Technologies"
    assert result["page_title"] == "Acme Technologies"
    assert result["meta_description"] == "Business software solutions"

    assert "contact@acme.com" in result["emails"]

    assert any(
        item["platform"] == "linkedin"
        for item in result["social_profiles"]
    )

    assert any(
        item["platform"] == "youtube"
        for item in result["social_profiles"]
    )

    assert result["source_url"] == "https://acme.com"
    assert result["verification_status"] == "unverified"


def test_extracts_page_without_optional_metadata():
    html = """
    <html>
        <body>
            <h1>Example Company</h1>
            <p>We build technology products.</p>
        </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert result["company_name_candidate"] is None
    assert result["meta_description"] is None
    assert result["emails"] == []
    assert result["social_profiles"] == []
    assert result["verification_status"] == "unverified"


def test_removes_script_and_style_content():
    html = """
    <html>
        <head>
            <title>Safe Company</title>
            <style>hidden-style-content</style>
        </head>
        <body>
            <script>secret-script-content</script>
            <h1>Safe Company</h1>
        </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://safe-company.com",
    )

    assert "secret-script-content" not in result["page_text_excerpt"]
    assert "hidden-style-content" not in result["page_text_excerpt"]
    assert "Safe Company" in result["page_text_excerpt"]


def test_limits_extracted_page_text():
    html = (
        "<html><body><p>"
        + ("A" * 10000)
        + "</p></body></html>"
    )

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert len(result["page_text_excerpt"]) <= 5000

def test_rejects_pagination_as_phone_number():
    html = """
    <html>
        <body>
            <p>Pages: 1 2 3 ... 23</p>
            <p>Phone: +91 9876543210</p>
        </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+91 9876543210" in result["phone_numbers"]
    assert not any(
        phone.replace(" ", "") == "12323"
        for phone in result["phone_numbers"]
    )


def test_rejects_phone_candidates_outside_digit_limits():
    html = """
    <html>
        <body>
            <p>Short: 12345</p>
            <p>Long: 12345678901234567890</p>
            <p>Valid: +1 212 555 0198</p>
        </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+1 212 555 0198" in result["phone_numbers"]
    assert not any(
        phone.replace(" ", "") in {
            "12345",
            "12345678901234567890",
        }
        for phone in result["phone_numbers"]
    )



@pytest.mark.parametrize(
    "status_code, html, expected_status",
    [
        (403, "", "access_forbidden"),
        (429, "", "rate_limited"),
        (200, "<html>g-recaptcha</html>", "captcha_detected"),
        (200, "<html>Access denied</html>", "access_denied"),
    ],
)
def test_scan_stops_when_homepage_restricts_access(
    monkeypatch,
    status_code,
    html,
    expected_status,
):
    monkeypatch.setattr(
        website,
        "fetch_public_website",
        lambda *args, **kwargs: {
            "requested_url": "https://example.com",
            "final_url": "https://example.com",
            "status_code": status_code,
            "fetched_at": "2026-12-26T00:00:00Z",
            "html": html,
            "response_bytes": len(html.encode("utf-8")),
        },
    )

    def unexpected_extraction(*args, **kwargs):
        raise AssertionError(
            "Restricted website content must not be extracted."
        )

    monkeypatch.setattr(
        website,
        "extract_website_intelligence",
        unexpected_extraction,
    )

    result = website.scan_public_website("https://example.com")

    assert result["status"] == "restricted"
    assert result["access_status"] == expected_status
    assert result["restriction_detected"] is True
    assert result["intelligence"] is None
    assert result["crawl_summary"]["pages_scanned"] == 0
    assert result["pages"][0]["status"] == "restricted"

@pytest.mark.parametrize(
    "status_code, html, expected_status",
    [
        (403, "", "access_forbidden"),
        (429, "", "rate_limited"),
        (200, "<html>g-recaptcha</html>", "captcha_detected"),
    ],
)
def test_restricted_subpage_is_not_extracted(
    monkeypatch,
    status_code,
    html,
    expected_status,
):
    original_extract = website.extract_website_intelligence
    extracted_urls = []

    homepage_html = """
    <html>
        <head><title>Example Company</title></head>
        <body><h1>Example Company</h1></body>
    </html>
    """

    def fake_fetch(url, **kwargs):
        if url == "https://example.com":
            return {
                "requested_url": url,
                "final_url": url,
                "status_code": 200,
                "fetched_at": "2026-12-26T00:00:00Z",
                "html": homepage_html,
                "response_bytes": len(homepage_html.encode("utf-8")),
            }

        return {
            "requested_url": url,
            "final_url": url,
            "status_code": status_code,
            "fetched_at": "2026-12-26T00:00:00Z",
            "html": html,
            "response_bytes": len(html.encode("utf-8")),
        }

    def tracked_extract(html, source_url):
        extracted_urls.append(source_url)
        return original_extract(html, source_url)

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)
    monkeypatch.setattr(
        website,
        "discover_internal_pages",
        lambda *args, **kwargs: ["https://example.com/about"],
    )
    monkeypatch.setattr(
        website,
        "load_robots_policy",
        lambda *args, **kwargs: (
            type(
                "AllowedRobots",
                (),
                {"can_fetch": lambda self, agent, url: True},
            )(),
            0.0,
            None,
        ),
    )
    monkeypatch.setattr(
        website,
        "extract_website_intelligence",
        tracked_extract,
    )

    result = website.scan_public_website("https://example.com")

    assert result["status"] == "success"
    assert result["crawl_summary"]["pages_scanned"] == 1
    assert result["crawl_summary"]["pages_restricted"] == 1
    assert result["crawl_summary"]["pages_failed"] == 0
    assert extracted_urls == ["https://example.com"]

    restricted = result["crawl_summary"]["failed_pages"][0]
    assert restricted["status"] == "restricted"
    assert restricted["access_status"] == expected_status
    assert restricted["restriction_detected"] is True


def test_normal_subpage_is_scanned_successfully(monkeypatch):
    homepage_html = """
    <html>
        <head><title>Example Company</title></head>
        <body><h1>Example Company</h1></body>
    </html>
    """
    about_html = """
    <html>
        <head><title>About Example</title></head>
        <body><h1>About our company</h1></body>
    </html>
    """

    def fake_fetch(url, **kwargs):
        html = homepage_html if url == "https://example.com" else about_html
        return {
            "requested_url": url,
            "final_url": url,
            "status_code": 200,
            "fetched_at": "2026-12-26T00:00:00Z",
            "html": html,
            "response_bytes": len(html.encode("utf-8")),
        }

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)
    monkeypatch.setattr(
        website,
        "discover_internal_pages",
        lambda *args, **kwargs: ["https://example.com/about"],
    )
    monkeypatch.setattr(
        website,
        "load_robots_policy",
        lambda *args, **kwargs: (
            type(
                "AllowedRobots",
                (),
                {"can_fetch": lambda self, agent, url: True},
            )(),
            0.0,
            None,
        ),
    )

    result = website.scan_public_website("https://example.com")

    assert result["status"] == "success"
    assert result["crawl_summary"]["pages_scanned"] == 2
    assert result["crawl_summary"]["pages_restricted"] == 0
    assert result["crawl_summary"]["pages_failed"] == 0
    assert len(result["pages"]) == 2
