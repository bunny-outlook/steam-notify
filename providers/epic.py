from typing import Any, Optional

from config import COUNTRY, EGDATA_API_KEY, EGDATA_API_URL, REQUEST_TIMEOUT
from providers.base import SESSION, StoreProvider, normalize_price


class EpicProvider(StoreProvider):
    def get_identifier(self, store_config: dict[str, Any]) -> Optional[Any]:
        return store_config.get("offer_id")

    def get_price(
        self,
        game: dict[str, Any],
        store_config: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        if not EGDATA_API_KEY:
            raise RuntimeError("EGDATA_API_KEY environment variable is missing")

        offer_id = store_config.get("offer_id")
        if not offer_id:
            raise ValueError(f"Epic offer_id is missing for {game['name']}")

        store_url = store_config.get("store_url")
        if not store_url:
            raise ValueError(f"Epic store_url is missing for {game['name']}")

        data = self._fetch_offer_data(game["name"], offer_id)
        currency, original_price, current_price = self._extract_prices(
            game["name"], data
        )
        discount = self._extract_discount(data, original_price, current_price)

        return normalize_price(
            name=game["name"],
            store="Epic Games",
            store_key="epic",
            identifier=offer_id,
            currency=currency,
            original_price=original_price,
            current_price=current_price,
            discount=discount,
            url=store_url,
        )

    def _fetch_offer_data(self, game_name: str, offer_id: str) -> dict[str, Any]:
        url = f"{EGDATA_API_URL.rstrip('/')}/offers/{offer_id}/price"

        response = SESSION.get(
            url,
            params={"country": COUNTRY},
            headers={
                "X-API-Key": EGDATA_API_KEY,
                "Accept": "application/json",
            },
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code == 404:
            try:
                error_data = response.json()
            except ValueError:
                error_data = {}
            raise RuntimeError(
                f"Epic price/offer not found for {game_name}: "
                f"{error_data.get('detail', response.text)}"
            )

        if response.status_code in (401, 403):
            raise RuntimeError(
                "EGData authentication failed. "
                "Check API key and offers:read permission."
            )

        response.raise_for_status()

        payload = response.json()
        data = payload.get("data", payload)
        if not isinstance(data, dict):
            raise ValueError(f"Unexpected EGData response for {game_name}")

        return data

    def _extract_prices(
        self,
        game_name: str,
        data: dict[str, Any],
    ) -> tuple[str, float, float]:
        price = data.get("price") or {}

        currency = data.get("currencyCode", price.get("currencyCode"))
        original_minor = data.get("originalPrice", price.get("originalPrice"))
        current_minor = data.get("discountPrice", price.get("discountPrice"))
        precision = data.get("precision", price.get("precision", 2))

        if not currency:
            raise ValueError(f"Currency missing in EGData response for {game_name}")
        if original_minor is None:
            raise ValueError(f"Original price missing for {game_name}")
        if current_minor is None:
            raise ValueError(f"Current price missing for {game_name}")
        if not isinstance(precision, int) or not 0 <= precision <= 6:
            raise ValueError(f"Invalid price precision: {precision}")

        divisor = 10**precision
        return currency, original_minor / divisor, current_minor / divisor

    def _extract_discount(
        self,
        data: dict[str, Any],
        original_price: float,
        current_price: float,
    ) -> int:
        discount = None

        for rule in data.get("appliedRules", []):
            percentage = rule.get("discountSetting", {}).get("discountPercentage")
            if percentage is not None:
                discount = percentage
                break

        if discount is None:
            if original_price > 0:
                discount = round((1 - current_price / original_price) * 100)
            else:
                discount = 0

        return max(0, min(100, int(discount)))
