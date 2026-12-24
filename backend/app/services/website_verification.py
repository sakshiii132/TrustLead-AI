
from ipaddress import ip_address
from urllib.parse import urlparse
import socket


def validate_public_url(url: str) -> dict:
    """
    Validate an HTTP/HTTPS URL and return its approved IP addresses.

    All resolved addresses must be globally routable.
    """

    if not isinstance(url, str) or not url.strip():
        raise ValueError("A website URL is required.")

    url = url.strip()

    try:
        parsed = urlparse(url)

        if parsed.scheme.lower() not in {"http", "https"}:
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.hostname:
            raise ValueError("The URL must contain a valid hostname.")

        if parsed.username or parsed.password:
            raise ValueError("URLs containing credentials are not allowed.")

        hostname = parsed.hostname.rstrip(".").lower()

        if hostname in {"localhost", "localhost.localdomain"}:
            raise ValueError("Localhost URLs are not allowed.")

        try:
            port = parsed.port
        except ValueError:
            raise ValueError("The URL contains an invalid port.")

        if port is not None and not (1 <= port <= 65535):
            raise ValueError("The URL contains an invalid port.")

        port = port or (443 if parsed.scheme.lower() == "https" else 80)

        try:
            ip = ip_address(hostname)
            addresses = [ip]
        except ValueError:
            try:
                address_results = socket.getaddrinfo(
                    hostname,
                    port,
                    type=socket.SOCK_STREAM,
                )
            except socket.gaierror:
                raise ValueError(
                    "The website hostname could not be resolved."
                )

            addresses = [
                ip_address(result[4][0].split("%")[0])
                for result in address_results
            ]

        if not addresses:
            raise ValueError("The hostname has no valid IP addresses.")

        for address in addresses:
            if not address.is_global:
                raise ValueError(
                    "Private, local and non-public network addresses are not allowed."
                )

        return {
            "valid": True,
            "url": url,
            "hostname": hostname,
            "port": port,
            "resolved_addresses": list(dict.fromkeys(
                str(address) for address in addresses
            )),
        }

    except ValueError:
        raise
    except Exception:
        raise ValueError("The website URL could not be validated.")
