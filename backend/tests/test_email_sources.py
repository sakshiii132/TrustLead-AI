from app.services.website_intelligence import _build_email_sources


def test_email_sources_include_their_origin_pages():
    pages = [
        {
            "source_url": "https://acme.com/",
            "page_title": "Acme Home",
            "emails": ["CONTACT@ACME.COM", "sales@acme.com"],
        },
        {
            "source_url": "https://acme.com/contact",
            "page_title": "Contact Acme",
            "emails": ["contact@acme.com"],
        },
    ]

    result = _build_email_sources(pages)

    contact = next(
        item for item in result
        if item["email"] == "contact@acme.com"
    )

    assert contact["source_urls"] == [
        "https://acme.com/",
        "https://acme.com/contact",
    ]
    assert contact["page_titles"] == [
        "Acme Home",
        "Contact Acme",
    ]
    assert contact["verification_status"] == "unverified"
    assert contact["supporting_page_count"] == 2


def test_email_sources_remove_duplicates():
    pages = [
        {
            "source_url": "https://example.com/",
            "page_title": "Home",
            "emails": ["info@example.com", "INFO@example.com"],
        },
    ]

    result = _build_email_sources(pages)

    assert len(result) == 1
    assert result[0]["email"] == "info@example.com"


def test_email_sources_handle_pages_without_emails():
    result = _build_email_sources([
        {
            "source_url": "https://example.com/",
            "page_title": "Home",
            "emails": [],
        },
    ])

    assert result == []
