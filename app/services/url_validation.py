# ruff: noqa: I001
import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit



ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443}


def _is_public_address(value: str) -> bool:
    address = ipaddress.ip_address(value.split("%", 1)[0])
    return address.is_global


def validate_product_url(url: str) -> str:
    """Validate a public HTTP(S) URL before fetching it.

    The fetch layer must still revalidate every redirect and pin/check the
    resolved destination at connection time to prevent DNS-rebinding SSRF.
    """
    candidate = url.strip()
    if not candidate or any(ord(char) < 32 for char in candidate):
        raise ValueError("A valid public http(s) product URL is required.")

    try:
        parsed = urlsplit(candidate)
        scheme = parsed.scheme.lower()
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("The product URL is malformed.") from exc

    if scheme not in ALLOWED_SCHEMES or not hostname:
        raise ValueError("A valid public http(s) product URL is required.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URLs containing embedded credentials are not allowed.")
    if port is not None and port not in ALLOWED_PORTS:
        raise ValueError("Only standard HTTP/HTTPS ports are allowed.")

    host = hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Local network addresses cannot be tracked.")

    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        try:
            ascii_host = host.encode("idna").decode("ascii")
            records = socket.getaddrinfo(
                ascii_host,
                port or (443 if scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        except (UnicodeError, socket.gaierror, OSError) as exc:
            raise ValueError("The product URL host could not be resolved.") from exc

        addresses = {record[4][0] for record in records}
        if not addresses or any(not _is_public_address(address) for address in addresses):
            raise ValueError("The product URL must resolve only to public IP addresses.")
        host = ascii_host
    else:
        if not literal.is_global:
            raise ValueError("Local or reserved IP addresses cannot be tracked.")
        host = literal.compressed

    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"

    return urlunsplit((scheme, netloc, parsed.path or "/", parsed.query, ""))
