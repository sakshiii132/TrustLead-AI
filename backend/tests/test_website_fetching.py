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
        self.closed = False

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
        self.closed = True


def test_fetch_uses_approved_ip(monkeypatch):
    response = FakeResponse()
    connections = []

    def fake_connection(host, port, approved_ips, timeout):
        assert host == "example.com"
        assert port == 80
        assert approved_ips == ["8.8.8.8"]

        connection = FakeConnection(response)
        connections.append(connection)
        return connection

    monkeypatch.setattr(
        website,
        "validate_public_url",
        lambda url: {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        },
    )
    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        fake_connection,
    )

    result = website.fetch_public_website("http://example.com")

    assert result["status_code"] == 200
    assert result["html"] == "<html>OK</html>"
    assert connections[0].closed


def test_redirect_destination_is_revalidated(monkeypatch):
    response = FakeResponse(
        status=302,
        headers={"Location": "http://127.0.0.1"},
    )

    connection_count = []

    def fake_validation(url):
        if url == "http://127.0.0.1":
            raise ValueError("Private destinations are not allowed.")

        return {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        }

    def fake_connection(*args, **kwargs):
        connection_count.append(1)
        return FakeConnection(response)

    monkeypatch.setattr(
        website,
        "validate_public_url",
        fake_validation,
    )
    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        fake_connection,
    )

    with pytest.raises(ValueError):
        website.fetch_public_website("http://example.com")

    assert len(connection_count) == 1


def test_rejects_oversized_content_length(monkeypatch):
    response = FakeResponse(
        headers={
            "Content-Type": "text/html",
            "Content-Length": str(website.MAX_RESPONSE_BYTES + 1),
        },
    )

    monkeypatch.setattr(
        website,
        "validate_public_url",
        lambda url: {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        },
    )
    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        lambda *args, **kwargs: FakeConnection(response),
    )

    with pytest.raises(ValueError, match="2 MB limit"):
        website.fetch_public_website("http://example.com")


def test_rejects_oversized_response_body(monkeypatch):
    response = FakeResponse(
        headers={"Content-Type": "text/html"},
        body=b"A" * (website.MAX_RESPONSE_BYTES + 1),
    )

    monkeypatch.setattr(
        website,
        "validate_public_url",
        lambda url: {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        },
    )
    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        lambda *args, **kwargs: FakeConnection(response),
    )

    with pytest.raises(ValueError, match="2 MB limit"):
        website.fetch_public_website("http://example.com")

def test_follows_valid_redirect_using_new_approved_ip(monkeypatch):
    responses = [
        FakeResponse(
            status=302,
            headers={"Location": "https://www.example.com/about"},
        ),
        FakeResponse(body=b"<html>Company page</html>"),
    ]

    connection_targets = []

    def fake_validation(url):
        if "www.example.com" in url:
            return {
                "hostname": "www.example.com",
                "port": 443,
                "resolved_addresses": ["1.1.1.1"],
            }

        return {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        }

    def fake_http(*args, **kwargs):
        connection_targets.append(("http", args[0], args[2]))
        return FakeConnection(responses.pop(0))

    def fake_https(*args, **kwargs):
        connection_targets.append(("https", args[0], args[2]))
        return FakeConnection(responses.pop(0))

    monkeypatch.setattr(website, "validate_public_url", fake_validation)
    monkeypatch.setattr(website, "PinnedHTTPConnection", fake_http)
    monkeypatch.setattr(website, "PinnedHTTPSConnection", fake_https)

    result = website.fetch_public_website("http://example.com")

    assert result["final_url"] == "https://www.example.com/about"
    assert result["html"] == "<html>Company page</html>"
    assert connection_targets == [
        ("http", "example.com", ["8.8.8.8"]),
        ("https", "www.example.com", ["1.1.1.1"]),
    ]


def test_https_uses_pinned_https_connection(monkeypatch):
    response = FakeResponse()
    calls = []

    def fake_https(host, port, approved_ips, timeout):
        calls.append((host, port, approved_ips))
        return FakeConnection(response)

    monkeypatch.setattr(
        website,
        "validate_public_url",
        lambda url: {
            "hostname": "example.com",
            "port": 443,
            "resolved_addresses": ["1.1.1.1"],
        },
    )

    monkeypatch.setattr(
        website,
        "PinnedHTTPSConnection",
        fake_https,
    )

    def unexpected_http(*args, **kwargs):
        raise AssertionError("HTTP connection should not be used.")

    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        unexpected_http,
    )

    result = website.fetch_public_website("https://example.com")

    assert result["status_code"] == 200
    assert calls == [("example.com", 443, ["1.1.1.1"])]


def test_detects_http_403():
    result = website.detect_access_restriction(403)

    assert result["access_status"] == "access_forbidden"
    assert result["restriction_detected"] is True


def test_detects_http_429():
    result = website.detect_access_restriction(429)

    assert result["access_status"] == "rate_limited"
    assert result["restriction_detected"] is True


def test_detects_captcha_html():
    result = website.detect_access_restriction(
        200,
        "<html><body><div class='g-recaptcha'>Verify you are human</div></body></html>",
    )

    assert result["access_status"] == "captcha_detected"


def test_detects_access_denied_html():
    result = website.detect_access_restriction(
        200,
        "<html><body>Access denied. You do not have permission to access this page.</body></html>",
    )

    assert result["access_status"] == "access_denied"


def test_normal_page_has_no_restriction():
    result = website.detect_access_restriction(
        200,
        "<html><body>Welcome to Example Company.</body></html>",
    )

    assert result is None


@pytest.mark.parametrize(
    "status",
    [403, 429],
)
def test_fetch_returns_structured_restriction_status(monkeypatch, status):
    response = FakeResponse(status=status)
    connection = FakeConnection(response)

    monkeypatch.setattr(
        website,
        "validate_public_url",
        lambda url: {
            "hostname": "example.com",
            "port": 80,
            "resolved_addresses": ["8.8.8.8"],
        },
    )
    monkeypatch.setattr(
        website,
        "PinnedHTTPConnection",
        lambda *args, **kwargs: connection,
    )

    result = website.fetch_public_website("http://example.com")

    assert result["status_code"] == status
    assert result["html"] == ""
    assert connection.closed

def test_detects_request_has_been_blocked_html():
    result = website.detect_access_restriction(
        200,
        "<html><body>Your request has been blocked. "
        "This could be due to several reasons.</body></html>",
    )

    assert result is not None
    assert result["access_status"] == "access_denied"
    assert result["restriction_detected"] is True
