from urllib.parse import urlparse


ALLOWED_SCHEMES = {"http", "https"}


def validate_product_url(url: str) -> str:
    """Basic URL validation; network-level SSRF protections are still required."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ALLOWED_SCHEMES or not parsed.hostname:
        raise ValueError("A valid http(s) product URL is required.")
    host = parsed.hostname.lower()
    if host in {"localhost"} or host.endswith((".localhost", ".local")):
        raise ValueError("Local network addresses cannot be tracked.")
    return url.strip()
