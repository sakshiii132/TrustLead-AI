@'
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
'@ | Set-Content -Path tests/test_website_fetching.py -Encoding utf8@'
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
'@ | Set-Content -Path tests/test_website_fetching.py -Encoding utf8import pytest

from app.services.website_verification import validate_public_url


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "http://localhost.localdomain",
        "http://127.0.0.1",
        "http://192.168.1.1",
        "http://10.0.0.1",
        "http://172.16.0.1",
        "http://169.254.169.254",
        "file:///etc/passwd",
        "ftp://example.com",
        "https://user:password@example.com",
        "",
        "not-a-url",
    ],
)
def test_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        validate_public_url(url)


def test_accepts_public_ip_address():
    result = validate_public_url("https://8.8.8.8")

    assert result["valid"] is True
    assert result["hostname"] == "8.8.8.8"


def test_rejects_invalid_port():
    with pytest.raises(ValueError):
        validate_public_url("https://example.com:99999")


def test_rejects_unresolvable_hostname(monkeypatch):
    import socket

    def fake_getaddrinfo(*args, **kwargs):
        raise socket.gaierror("Name or service not known")

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    with pytest.raises(ValueError, match="could not be resolved"):
        validate_public_url("https://unresolvable-example.invalid")
