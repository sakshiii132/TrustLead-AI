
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
