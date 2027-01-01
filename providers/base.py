from abc import ABC, abstractmethod
from typing import Any, Optional

import requests

from config import COUNTRY, CURRENCY

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "GamePriceTracker/2.0"})


def normalize_price(
    name: str,
    store: str,
    store_key: str,
    identifier: Any,
    currency: str,
    original_price: float,
    current_price: float,
    discount: int,
    url: str,
) -> dict[str, Any]:
    if currency != CURRENCY:
        raise ValueError(
            f"Unexpected currency {currency}. "
            f"Expected {CURRENCY} for {COUNTRY}."
        )

    return {
        "name": name,
        "store": store,
        "store_key": store_key.lower(),
        "identifier": str(identifier),
        "currency": currency,
        "original_price": float(original_price),
        "current_price": float(current_price),
        "discount": int(discount),
        "url": url,
    }


class StoreProvider(ABC):
    @abstractmethod
    def get_price(
        self,
        game: dict[str, Any],
        store_config: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Fetch and return normalized price data for a game."""

    @abstractmethod
    def get_identifier(
        self,
        store_config: dict[str, Any],
    ) -> Optional[Any]:
        """Return the unique store identifier from store_config."""
