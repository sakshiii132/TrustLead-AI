import http.client
import ipaddress
import socket
import ssl
import certifi


class PinnedHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that connects only to pre-approved public IPs."""

    def __init__(self, host, port, approved_ips, timeout=10):
        super().__init__(host, port, timeout=timeout)

        self.approved_ips = PinnedHTTPConnection._validate_ips(approved_ips)

    @staticmethod
    def _validate_ips(approved_ips):
        if not approved_ips:
            raise ValueError("No approved IP addresses were provided.")

        addresses = []

        for value in approved_ips:
            address = ipaddress.ip_address(value)

            if not address.is_global:
                raise ValueError("Only globally routable IP addresses are allowed.")

            addresses.append(str(address))

        return tuple(dict.fromkeys(addresses))

    def connect(self):
        errors = []

        for address in self.approved_ips:
            try:
                self.sock = socket.create_connection(
                    (address, self.port),
                    timeout=self.timeout,
                )
                return
            except OSError as exc:
                errors.append(exc)

        raise OSError(
            "Could not connect to any approved public IP address."
        ) from (errors[-1] if errors else None)


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection with IP pinning and hostname certificate validation."""

    def __init__(
        self,
        host,
        port,
        approved_ips,
        timeout=10,
        context=None,
    ):
        http.client.HTTPSConnection.__init__(
            self,
            host,
            port,
            timeout=timeout,
            context=context or ssl.create_default_context(cafile=certifi.where()),
        )

        self.approved_ips = PinnedHTTPConnection._validate_ips(approved_ips)

    def connect(self):
        errors = []

        for address in self.approved_ips:
            raw_socket = None

            try:
                raw_socket = socket.create_connection(
                    (address, self.port),
                    timeout=self.timeout,
                )

                self.sock = self._context.wrap_socket(
                    raw_socket,
                    server_hostname=self.host,
                )
                return

            except ssl.SSLCertVerificationError:
                if raw_socket is not None:
                    raw_socket.close()
                raise

            except ssl.SSLError:
                if raw_socket is not None:
                    raw_socket.close()
                raise

            except OSError as exc:
                errors.append(exc)

                if raw_socket is not None:
                    raw_socket.close()

        raise OSError(
            "Could not establish a secure connection to any approved IP."
        ) from (errors[-1] if errors else None)
