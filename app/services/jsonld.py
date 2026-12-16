import json
from decimal import Decimal, InvalidOperation
from typing import Any


def _walk_json(value: Any):
    if isinstance(value, dict):
        yield value
        graph = value.get("@graph")
        if graph is not None:
            yield from _walk_json(graph)
        for key, child in value.items():
            if key != "@graph" and isinstance(child, (dict, list)):
                yield from _walk_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json(child)


def _types(node: dict[str, Any]) -> set[str]:
    raw = node.get("@type", [])
    if isinstance(raw, str):
        raw = [raw]
    return {str(item).rsplit("/", 1)[-1].lower() for item in raw}


def _as_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        amount = Decimal(str(value).replace(",", "").strip())
        return amount if amount >= 0 else None
    except (InvalidOperation, ValueError):
        return None


def extract_product_jsonld(html: str) -> list[dict[str, Any]]:
    """Extract normalized Product/Offer candidates from JSON-LD script blocks.

    This parser deliberately returns candidates rather than asserting identity:
    callers must validate brand/model/GTIN and product variants before matching.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    results: list[dict[str, Any]] = []

    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            payload = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue

        for node in _walk_json(payload):
            if "product" not in _types(node):
                continue

            offers = node.get("offers", [])
            if isinstance(offers, dict):
                offers = [offers]
            if not isinstance(offers, list):
                offers = []

            valid_offers = []
            for offer in offers:
                if not isinstance(offer, dict):
                    continue
                price = _as_decimal(offer.get("price") or offer.get("lowPrice"))
                if price is None:
                    continue
                valid_offers.append({
                    "price": price,
                    "currency": offer.get("priceCurrency"),
                    "availability": offer.get("availability"),
                    "url": offer.get("url"),
                })

            brand = node.get("brand")
            if isinstance(brand, dict):
                brand = brand.get("name")

            results.append({
                "name": node.get("name"),
                "brand": brand if isinstance(brand, str) else None,
                "model": node.get("model"),
                "gtin": node.get("gtin13") or node.get("gtin") or node.get("gtin14"),
                "sku": node.get("sku"),
                "url": node.get("url"),
                "image": node.get("image"),
                "offers": valid_offers,
            })

    return results
