import socket

import pytest

from app.services.url_validation import validate_product_url


def test_accepts_public_https_domain(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))
        ],
    )
    assert validate_product_url("https://Example.com/product/1") == (
        "https://example.com/product/1"
    )


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/item",
        "http://localhost/admin",
        "http://127.0.0.1/private",
        "http://192.168.1.10/",
        "http://169.254.169.254/latest/meta-data/",
        "https://user:pass@example.com/item",
        "https://example.com:8443/item",
    ],
)
def test_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        validate_product_url(url)


def test_rejects_domain_resolving_to_private_ip(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443))
        ],
    )
    with pytest.raises(ValueError, match="public IP"):
        validate_product_url("https://store.example/product")


def test_rejects_mixed_public_and_private_dns_answers(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443)),
        ],
    )
    with pytest.raises(ValueError, match="public IP"):
        validate_product_url("https://store.example/product")


def test_rejects_unresolvable_domain(monkeypatch):
    def fail(*args, **kwargs):
        raise socket.gaierror("not found")

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    with pytest.raises(ValueError, match="could not be resolved"):
        validate_product_url("https://missing.example/item")
