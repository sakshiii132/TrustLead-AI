import pytest

from app.services import website_intelligence as website


class FakeResponse:
    def __init__(self, status=200, headers=None, body=b"<html>OK</html>"):
        self.status = status
        self.headers = headers or {
            "Content-Type": "text/html",
            "Content-Length": str(len(body)),
        }
        self.body = body

    def getheader(self, name):
        return self.headers.get(name)

    def read(self, amount):
        return self.body[:amount]


class FakeConnection:
    def __init__(self, response):
        self.response = response
        self.sock = self

    def connect(self):
        pass

    def settimeout(self, timeout):
        pass

    def putrequest(self, *args, **kwargs):
        pass

    def putheader(self, *args):
        pass

    def endheaders(self):
        pass

    def getresponse(self):
        return self.response

    def close(self):
        pass


def test_subpage_external_redirect_is_blocked_before_validation(monkeypatch):
    response = FakeResponse(
        status=302,
        headers={"Location": "https://external.example/about"},
    )

    validation_calls = []
    connection_calls = []

    def fake_validation(url):
        validation_calls.append(url)
        return {
            "hostname": "example.com",
            "port": 443,
            "resolved_addresses": ["8.8.8.8"],
        }

    def fake_connection(*args, **kwargs):
        connection_calls.append(args)
        return FakeConnection(response)

    monkeypatch.setattr(website, "validate_public_url", fake_validation)
    monkeypatch.setattr(
        website,
        "PinnedHTTPSConnection",
        fake_connection,
    )

    with pytest.raises(ValueError, match="leaves the original website"):
        website.fetch_public_website(
            "https://example.com/about",
            allowed_origin="https://example.com",
        )

    # Only the initial URL is validated. The external redirect is rejected
    # before DNS validation and before another connection is opened.
    assert validation_calls == ["https://example.com/about"]
    assert len(connection_calls) == 1


def test_scan_stops_when_aggregate_byte_budget_is_exhausted(monkeypatch):
    monkeypatch.setattr(website, "MAX_SCAN_BYTES", 100)

    homepage_html = """
    <html>
        <head><title>Example Company</title></head>
        <body>
            <h1>Example Company</h1>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </body>
    </html>
    """

    subpage_html = """
    <html>
        <head><title>About Example</title></head>
        <body><h1>About Example</h1></body>
    </html>
    """

    calls = []

    def fake_fetch(url, **kwargs):
        calls.append((url, kwargs))

        if url == "https://example.com/robots.txt":
            return {
                "requested_url": url,
                "final_url": url,
                "status_code": 404,
                "html": "",
                "response_bytes": 0,
                "fetched_at": "2026-12-24T00:00:00+00:00",
            }

        if url == "https://example.com":
            return {
                "requested_url": url,
                "final_url": url,
                "status_code": 200,
                "html": homepage_html,
                "response_bytes": 60,
                "fetched_at": "2026-12-24T00:00:00+00:00",
            }

        if url == "https://example.com/about":
            assert kwargs["allowed_origin"] == "https://example.com"
            assert kwargs["max_response_bytes"] == 40

            return {
                "requested_url": url,
                "final_url": url,
                "status_code": 200,
                "html": subpage_html,
                "response_bytes": 40,
                "fetched_at": "2026-12-24T00:00:00+00:00",
            }

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)

    result = website.scan_public_website("https://example.com")

    assert [call[0] for call in calls] == [
        "https://example.com",
        "https://example.com/robots.txt",
        "https://example.com/about",
    ]

    assert result["intelligence"]["pages_scanned"] == 2

    skipped = [
        item
        for item in result["crawl_summary"]["failed_pages"]
        if item["status"] == "skipped"
    ]

    assert len(skipped) == 1
    assert "size limit" in skipped[0]["reason"].lower()



def _robots_test_homepage():
    return """
    <html>
        <head><title>Example Company</title></head>
        <body>
            <h1>Example Company</h1>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </body>
    </html>
    """


def _robots_test_page(url, html, status=200):
    return {
        "requested_url": url,
        "final_url": url,
        "status_code": status,
        "html": html,
        "response_bytes": len(html.encode("utf-8")),
        "fetched_at": "2026-12-24T00:00:00+00:00",
    }


def test_robots_disallow_skips_internal_page(monkeypatch):
    calls = []

    def fake_fetch(url, **kwargs):
        calls.append(url)

        if url.endswith("/robots.txt"):
            return _robots_test_page(
                url,
                "User-agent: TRUSTLEAD-AI\nDisallow: /about\n",
            )

        if url == "https://example.com":
            return _robots_test_page(url, _robots_test_homepage())

        if url == "https://example.com/contact":
            return _robots_test_page(
                url,
                "<html><title>Contact</title></html>",
            )

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)

    result = website.scan_public_website("https://example.com")

    assert "https://example.com/about" not in calls
    assert "https://example.com/contact" in calls
    assert result["intelligence"]["pages_scanned"] == 2

    skipped = result["crawl_summary"]["failed_pages"]
    assert any(
        item["requested_url"].endswith("/about")
        and "robots.txt" in item["reason"]
        for item in skipped
    )


def test_robots_allow_rule_overrides_disallow(monkeypatch):
    calls = []

    def fake_fetch(url, **kwargs):
        calls.append(url)

        if url.endswith("/robots.txt"):
            return _robots_test_page(
                url,
                "User-agent: TRUSTLEAD-AI\n"
                "Disallow: /\n"
                "Allow: /about\n",
            )

        if url == "https://example.com":
            return _robots_test_page(url, _robots_test_homepage())

        if url == "https://example.com/about":
            return _robots_test_page(
                url,
                "<html><title>About</title><h1>About us</h1></html>",
            )

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)

    result = website.scan_public_website("https://example.com")

    assert "https://example.com/about" in calls
    assert result["intelligence"]["pages_scanned"] == 2


def test_robots_fetch_failure_stops_internal_crawling(monkeypatch):
    calls = []

    def fake_fetch(url, **kwargs):
        calls.append(url)

        if url.endswith("/robots.txt"):
            raise ValueError("Robots request timed out.")

        if url == "https://example.com":
            return _robots_test_page(url, _robots_test_homepage())

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)

    result = website.scan_public_website("https://example.com")

    assert calls == [
        "https://example.com",
        "https://example.com/robots.txt",
    ]
    assert result["intelligence"]["pages_scanned"] == 1
    assert result["crawl_summary"]["pages_skipped"] == 2


def test_robots_crawl_delay_is_applied_before_first_internal_page(monkeypatch):
    calls = []
    delays = []

    def fake_sleep(seconds):
        delays.append(seconds)

    def fake_fetch(url, **kwargs):
        calls.append(url)

        if url.endswith("/robots.txt"):
            return _robots_test_page(
                url,
                "User-agent: TRUSTLEAD-AI\nCrawl-delay: 1\n",
            )

        if url == "https://example.com":
            return _robots_test_page(url, _robots_test_homepage())

        if url == "https://example.com/about":
            return _robots_test_page(
                url,
                "<html><title>About</title></html>",
            )

        if url == "https://example.com/contact":
            return _robots_test_page(
                url,
                "<html><title>Contact</title></html>",
            )

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)
    monkeypatch.setattr(website.time, "sleep", fake_sleep)

    website.scan_public_website("https://example.com")

    assert delays == [1.0, 1.0]

def test_discovers_contact_page_from_an_internal_page(monkeypatch):
    calls = []

    homepage = """
    <html>
        <head><title>Example Company</title></head>
        <body>
            <h1>Example Company</h1>
            <a href="/about">About</a>
        </body>
    </html>
    """

    about_page = """
    <html>
        <head><title>About Example</title></head>
        <body>
            <h1>About Us</h1>
            <a href="/contact">Contact</a>
        </body>
    </html>
    """

    contact_page = """
    <html>
        <head><title>Contact Example</title></head>
        <body>
            <h1>Contact Us</h1>
            <p>Email: hello@acme.test</p>
        </body>
    </html>
    """

    def fake_fetch(url, **kwargs):
        calls.append(url)

        if url == "https://example.com/robots.txt":
            return _robots_test_page(url, "", status=404)

        if url == "https://example.com":
            return _robots_test_page(url, homepage)

        if url == "https://example.com/about":
            return _robots_test_page(url, about_page)

        if url == "https://example.com/contact":
            return _robots_test_page(url, contact_page)

        raise AssertionError(f"Unexpected page fetched: {url}")

    monkeypatch.setattr(website, "fetch_public_website", fake_fetch)

    result = website.scan_public_website("https://example.com")

    assert "https://example.com/about" in calls
    assert "https://example.com/contact" in calls
    assert result["intelligence"]["pages_scanned"] == 3
    assert "hello@acme.test" in result["intelligence"]["emails"]

    email_source = next(
        item
        for item in result["intelligence"]["email_sources"]
        if item["email"] == "hello@acme.test"
    )

    assert email_source["source_urls"] == [
        "https://example.com/contact"
    ]
    assert email_source["verification_status"] == "unverified"

    evidence = result["intelligence"]["evidence_summary"]

    assert evidence["company_name"]["value"] == "Example Company"
    assert evidence["company_name"]["verification_status"] == "unverified"

    assert evidence["employee_count"]["value"] is None
    assert evidence["employee_count"]["verification_status"] == "insufficient"

    assert evidence["revenue"]["value"] is None
    assert evidence["revenue"]["verification_status"] == "insufficient"

    assert evidence["contacts"]["unique_email_count"] == 1
    assert evidence["contacts"]["unique_phone_count"] == 0

    assert len(evidence["source_pages"]) == 3
    assert {
        page["source_url"] for page in evidence["source_pages"]
    } == {
        "https://example.com",
        "https://example.com/about",
        "https://example.com/contact",
    }
