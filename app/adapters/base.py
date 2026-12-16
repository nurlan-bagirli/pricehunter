from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass
class ProductOffer:
    store_key: str
    source_url: str
    title: str
    price: Decimal
    currency: str
    availability: str = "unknown"
    image_url: str | None = None
    brand: str | None = None
    model: str | None = None
    gtin: str | None = None
    collected_at: datetime | None = None
    raw_attributes: dict[str, Any] | None = None


class StoreAdapter(ABC):
    """Contract implemented by each supported store.

    Adapters must fail explicitly when extraction is uncertain. They must not
    turn blocked requests, parse failures, or missing prices into zero prices.
    """

    key: str
    domains: tuple[str, ...]

    @abstractmethod
    async def fetch_offer(self, url: str) -> ProductOffer:
        raise NotImplementedError
