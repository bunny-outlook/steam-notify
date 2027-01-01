from typing import Any, Optional

from config import COUNTRY, REQUEST_TIMEOUT, STEAM_API_URL
from providers.base import SESSION, StoreProvider, normalize_price


class SteamProvider(StoreProvider):
    def get_identifier(self, store_config: dict[str, Any]) -> Optional[Any]:
        return store_config.get("app_id")

    def get_price(
        self,
        game: dict[str, Any],
        store_config: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        app_id = store_config["app_id"]

        response = SESSION.get(
            STEAM_API_URL,
            params={
                "appids": app_id,
                "cc": COUNTRY,
                "l": "english",
                "filters": "price_overview",
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        app_data = response.json().get(str(app_id))
        if not app_data or not app_data.get("success"):
            raise RuntimeError(f"Steam returned no data for {app_id}")

        price = app_data.get("data", {}).get("price_overview")
        if not price:
            return None

        return normalize_price(
            name=game["name"],
            store="Steam",
            store_key="steam",
            identifier=app_id,
            currency=price["currency"],
            original_price=price["initial"] / 100,
            current_price=price["final"] / 100,
            discount=price["discount_percent"],
            url=f"https://store.steampowered.com/app/{app_id}/",
        )
