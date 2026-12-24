import ssl

import pytest

from app.services import pinned_http


class FakeSocket:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeSSLContext:
    def __init__(self):
        self.server_hostname = None

    def wrap_socket(self, raw_socket, server_hostname):
        self.server_hostname = server_hostname
        return raw_socket


def test_rejects_private_ip_addresses():
    with pytest.raises(ValueError):
        pinned_http.PinnedHTTPConnection(
            "example.com",
            80,
            ["127.0.0.1"],
        )


def test_http_connects_to_approved_ip(monkeypatch):
    fake_socket = FakeSocket()
    calls = []

    def fake_create_connection(address, timeout=None):
        calls.append((address, timeout))
        return fake_socket

    monkeypatch.setattr(
        pinned_http.socket,
        "create_connection",
        fake_create_connection,
    )

    connection = pinned_http.PinnedHTTPConnection(
        "example.com",
        80,
        ["8.8.8.8"],
    )

    connection.connect()

    assert calls[0][0] == ("8.8.8.8", 80)
    assert connection.sock is fake_socket


def test_https_uses_original_hostname_for_tls(monkeypatch):
    fake_socket = FakeSocket()
    fake_context = FakeSSLContext()

    monkeypatch.setattr(
        pinned_http.socket,
        "create_connection",
        lambda address, timeout=None: fake_socket,
    )

    connection = pinned_http.PinnedHTTPSConnection(
        "example.com",
        443,
        ["8.8.8.8"],
        context=fake_context,
    )

    connection.connect()

    assert fake_context.server_hostname == "example.com"
    assert connection.sock is fake_socket


def test_https_rejects_certificate_verification_failure(monkeypatch):
    fake_socket = FakeSocket()
    fake_context = FakeSSLContext()

    def reject_certificate(raw_socket, server_hostname):
        raise ssl.SSLCertVerificationError(
            "Certificate verification failed"
        )

    fake_context.wrap_socket = reject_certificate

    monkeypatch.setattr(
        pinned_http.socket,
        "create_connection",
        lambda address, timeout=None: fake_socket,
    )

    connection = pinned_http.PinnedHTTPSConnection(
        "example.com",
        443,
        ["8.8.8.8"],
        context=fake_context,
    )

    with pytest.raises(ssl.SSLCertVerificationError):
        connection.connect()

    assert fake_socket.closed is True


def test_http_rejects_empty_approved_ip_list():
    with pytest.raises(ValueError):
        pinned_http.PinnedHTTPConnection(
            "example.com",
            80,
            [],
        )
