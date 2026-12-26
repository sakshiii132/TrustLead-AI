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



def test_rejects_report_years_and_statistics_as_phone_numbers():
    html = """
    <html><body>
        <p>Report period: 2024-2025</p>
        <p>Reports published: 360 2026</p>
        <p>Reference number: 8860726</p>
        <p>Phone: +91 9876543210</p>
    </body></html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+91 9876543210" in result["phone_numbers"]
    assert result["phone_numbers"] == ["+91 9876543210"]


def test_extracts_phone_number_from_tel_link():
    html = """
    <html><body>
        <a href="tel:+91 9876543210">Call us</a>
    </body></html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+91 9876543210" in result["phone_numbers"]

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

def test_rejects_report_years_and_statistics_as_phone_numbers():
    html = """
    <html><body>
        <p>Report period: 2024-2025</p>
        <p>Reports published: 360 2026</p>
        <p>Reference number: 8860726</p>
        <p>Phone: +91 9876543210</p>
    </body></html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+91 9876543210" in result["phone_numbers"]
    assert result["phone_numbers"] == ["+91 9876543210"]


def test_extracts_phone_number_from_tel_link():
    html = """
    <html><body>
        <a href="tel:+91 9876543210">Call us</a>
    </body></html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert "+91 9876543210" in result["phone_numbers"]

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


def test_prefers_schema_org_company_name():
    html = """
    <html>
      <head>
        <title>Home | Official Website</title>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "Corporation",
          "name": "Microsoft Corporation"
        }
        </script>
      </head>
      <body>
        <img class="company-logo" alt="Microsoft">
      </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://microsoft.com",
    )

    assert result["company_name_candidate"] == "Microsoft Corporation"
    assert result["company_name_source"] == "schema_org"
    assert result["company_name_confidence"] == 0.98


def test_uses_logo_alt_when_higher_priority_metadata_missing():
    html = """
    <html>
      <head><title>Home | Official Website</title></head>
      <body>
        <img class="site-logo" alt="Acme Technologies">
      </body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://acme.com",
    )

    assert result["company_name_candidate"] == "Acme Technologies"
    assert result["company_name_source"] == "logo_alt"


def test_rejects_generic_page_title():
    html = """
    <html>
      <head><title>Home | Official Website</title></head>
      <body><p>Welcome to our website.</p></body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://example.com",
    )

    assert result["company_name_candidate"] is None
    assert result["company_name_source"] is None
    assert result["company_name_confidence"] == 0.0


def test_uses_cleaned_page_title_as_fallback():
    html = """
    <html>
      <head><title>Acme Technologies | Home</title></head>
      <body><p>Business software solutions.</p></body>
    </html>
    """

    result = extract_website_intelligence(
        html,
        "https://acme.com",
    )

    assert result["company_name_candidate"] == "Acme Technologies"
    assert result["company_name_source"] == "page_title"


def test_extracts_employee_count_from_schema_org():
    html = """
    <html><head>
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Corporation",
        "name": "Acme Technologies",
        "numberOfEmployees": {
          "@type": "QuantitativeValue",
          "value": 125
        }
      }
      </script>
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["employee_count_candidate"] == 125
    assert result["employee_count_source"] == "schema_org"
    assert result["employee_count_confidence"] == 0.98


def test_extracts_annual_revenue_with_currency_from_schema_org():
    html = """
    <html><head>
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Acme Technologies",
        "annualRevenue": {
          "@type": "MonetaryAmount",
          "value": 2500000,
          "currency": "INR"
        }
      }
      </script>
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["revenue_candidate"] == {
        "amount": 2500000,
        "currency": "INR",
    }
    assert result["revenue_source"] == "schema_org"
    assert result["revenue_confidence"] == 0.98


def test_rejects_invalid_schema_org_company_metrics():
    html = """
    <html><head>
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Acme Technologies",
        "numberOfEmployees": -10,
        "annualRevenue": "unknown"
      }
      </script>
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["employee_count_candidate"] is None
    assert result["employee_count_confidence"] == 0.0
    assert result["revenue_candidate"] is None
    assert result["revenue_confidence"] == 0.0


def test_returns_empty_metrics_without_schema_org_evidence():
    html = """
    <html>
      <head><title>Acme Technologies</title></head>
      <body><p>Serving customers worldwide.</p></body>
    </html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["employee_count_candidate"] is None
    assert result["employee_count_source"] is None
    assert result["revenue_candidate"] is None
    assert result["revenue_source"] is None


def test_rejects_placeholder_and_malformed_emails():
    html = """
    <html><body>
      <p>Contact: info@example.com</p>
      <p>Sales: user@localhost</p>
      <p>Invalid: user..name@acme.com</p>
      <p>Invalid: .user@acme.com</p>
      <p>Invalid: user@-acme.com</p>
      <p>Valid: sales@acme.com</p>
    </body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["emails"] == ["sales@acme.com"]


def test_rejects_repeated_and_sequential_phone_numbers():
    html = """
    <html><body>
      <p>Repeated: 9999999999</p>
      <p>Sequential: 1234567890</p>
      <p>Valid: +91 9876543210</p>
    </body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert "+91 9876543210" in result["phone_numbers"]
    assert not any(
        phone.replace(" ", "") in {
            "9999999999",
            "1234567890",
        }
        for phone in result["phone_numbers"]
    )


def test_company_name_cleaner_rejects_generic_page_labels():
    from app.services.website_intelligence import _clean_company_name

    invalid_names = [
        "Home",
        "Welcome",
        "Contact Us",
        "About Us",
        "Our Services",
        "Sign In",
        "Privacy Policy",
        "Page Not Found",
    ]

    for name in invalid_names:
        assert _clean_company_name(name) is None


def test_company_name_cleaner_preserves_real_company_names():
    from app.services.website_intelligence import _clean_company_name

    assert _clean_company_name("Acme Technologies - Home") == "Acme Technologies"
    assert _clean_company_name("Acme Technologies | Contact Us") == "Acme Technologies"
    assert _clean_company_name("CloudNova") == "CloudNova"


def test_heading_extraction_rejects_generic_and_duplicate_headings():
    html = """
    <html><body>
      <h1>Home</h1>
      <h2>Contact Us</h2>
      <h2>Privacy Policy</h2>
      <h2>Our AI Platform</h2>
      <h2>Our AI Platform</h2>
      <h3>Enterprise Lead Intelligence</h3>
    </body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert "Home" not in result["headings"]
    assert "Contact Us" not in result["headings"]
    assert "Privacy Policy" not in result["headings"]
    assert result["headings"].count("Our AI Platform") == 1
    assert "Enterprise Lead Intelligence" in result["headings"]


def test_heading_extraction_preserves_meaningful_business_headings():
    html = """
    <html><body>
      <h1>Acme Technologies</h1>
      <h2>Trusted Data Solutions for Modern Businesses</h2>
      <h3>Our Enterprise Products</h3>
    </body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert "Acme Technologies" in result["headings"]
    assert "Trusted Data Solutions for Modern Businesses" in result["headings"]
    assert "Our Enterprise Products" in result["headings"]


def test_meta_description_rejects_generic_boilerplate():
    html = """
    <html><head>
      <meta name="description" content="Welcome to our website">
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["meta_description"] is None


def test_meta_description_preserves_meaningful_business_summary():
    html = """
    <html><head>
      <meta name="description"
            content="  Business   software solutions for modern enterprises.  ">
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["meta_description"] == (
        "Business software solutions for modern enterprises."
    )


def test_meta_description_rejects_excessively_long_content():
    description = "A" * 501
    html = f"""
    <html><head>
      <meta name="description" content="{description}">
    </head><body></body></html>
    """

    result = extract_website_intelligence(html, "https://acme.com")

    assert result["meta_description"] is None


def test_aggregate_page_claim_returns_insufficient_without_evidence():
    result = website._aggregate_page_claim(
        [],
        "employee_count_candidate",
        "employee_count_source",
        "employee_count_confidence",
    )

    assert result["value"] is None
    assert result["verification_status"] == "insufficient"


def test_aggregate_page_claim_marks_single_page_as_unverified():
    pages = [{
        "employee_count_candidate": 125,
        "employee_count_source": "schema_org",
        "employee_count_confidence": 0.98,
        "source_url": "https://acme.com/about",
    }]

    result = website._aggregate_page_claim(
        pages,
        "employee_count_candidate",
        "employee_count_source",
        "employee_count_confidence",
    )

    assert result["value"] == 125
    assert result["verification_status"] == "unverified"
    assert result["supporting_page_count"] == 1


def test_aggregate_page_claim_marks_matching_values_consistent():
    pages = [
        {
            "employee_count_candidate": 125,
            "employee_count_source": "schema_org",
            "employee_count_confidence": 0.98,
            "source_url": "https://acme.com",
        },
        {
            "employee_count_candidate": 125,
            "employee_count_source": "schema_org",
            "employee_count_confidence": 0.98,
            "source_url": "https://acme.com/about",
        },
    ]

    result = website._aggregate_page_claim(
        pages,
        "employee_count_candidate",
        "employee_count_source",
        "employee_count_confidence",
    )

    assert result["value"] == 125
    assert result["verification_status"] == "consistent"
    assert result["supporting_page_count"] == 2


def test_aggregate_page_claim_preserves_conflicting_candidates():
    pages = [
        {
            "employee_count_candidate": 125,
            "employee_count_source": "schema_org",
            "employee_count_confidence": 0.98,
            "source_url": "https://acme.com",
        },
        {
            "employee_count_candidate": 150,
            "employee_count_source": "schema_org",
            "employee_count_confidence": 0.98,
            "source_url": "https://acme.com/about",
        },
    ]

    result = website._aggregate_page_claim(
        pages,
        "employee_count_candidate",
        "employee_count_source",
        "employee_count_confidence",
    )

    assert result["value"] is None
    assert result["verification_status"] == "conflict"
    assert {item["value"] for item in result["candidates"]} == {125, 150}


def test_aggregate_page_claim_detects_revenue_currency_conflict():
    pages = [
        {
            "revenue_candidate": {"amount": 2500000, "currency": "INR"},
            "revenue_source": "schema_org",
            "revenue_confidence": 0.98,
            "source_url": "https://acme.com",
        },
        {
            "revenue_candidate": {"amount": 2500000, "currency": "USD"},
            "revenue_source": "schema_org",
            "revenue_confidence": 0.98,
            "source_url": "https://acme.com/about",
        },
    ]

    result = website._aggregate_page_claim(
        pages,
        "revenue_candidate",
        "revenue_source",
        "revenue_confidence",
    )

    assert result["value"] is None
    assert result["verification_status"] == "conflict"
    assert len(result["candidates"]) == 2
