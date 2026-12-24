import pytest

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
