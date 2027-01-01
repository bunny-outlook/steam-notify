
import requests

from config import (
    COUNTRY,
    CURRENCY,
    REQUEST_TIMEOUT,
    STEAM_API_URL,
    EGDATA_API_URL,
    EGDATA_API_KEY
)


SESSION = requests.Session()

SESSION.headers.update({
    "User-Agent": "GamePriceTracker/2.0"
})


# ============================================================
# COMMON PRICE STRUCTURE
# ============================================================

def normalize_price(
    name,
    store,
    identifier,
    currency,
    original_price,
    current_price,
    discount,
    url
):

    if currency != CURRENCY:
        raise ValueError(
            f"Unexpected currency {currency}. "
            f"Expected {CURRENCY} for {COUNTRY}."
        )

    return {
        "name": name,
        "store": store,
        "store_key": store.lower(),
        "identifier": str(identifier),
        "currency": currency,
        "original_price": float(original_price),
        "current_price": float(current_price),
        "discount": int(discount),
        "url": url
    }


# ============================================================
# STEAM PROVIDER
# ============================================================

class SteamProvider:

    @staticmethod
    def get_price(game, store_config):

        app_id = store_config["app_id"]

        response = SESSION.get(
            STEAM_API_URL,
            params={
                "appids": app_id,
                "cc": COUNTRY,
                "l": "english",
                "filters": "price_overview"
            },
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        result = response.json()

        app_data = result.get(str(app_id))

        if not app_data or not app_data.get("success"):
            raise RuntimeError(
                f"Steam returned no data for {app_id}"
            )

        data = app_data.get("data", {})

        price = data.get("price_overview")

        if not price:
            return None

        return normalize_price(
            name=game["name"],
            store="Steam",
            identifier=app_id,
            currency=price["currency"],
            original_price=price["initial"] / 100,
            current_price=price["final"] / 100,
            discount=price["discount_percent"],
            url=(
                f"https://store.steampowered.com/app/"
                f"{app_id}/"
            )
        )


# ============================================================
# EPIC GAMES PROVIDER
# ============================================================

class EpicProvider:

    @staticmethod
    def get_price(game, store_config):

        if not EGDATA_API_KEY:
            raise RuntimeError(
                "EGDATA_API_KEY environment variable is missing"
            )

        offer_id = store_config.get("offer_id")

        if not offer_id:
            raise ValueError(
                f"Epic offer_id is missing for {game['name']}"
            )

        url = (
            f"{EGDATA_API_URL}/offers/"
            f"{offer_id}/price"
        )

        response = SESSION.get(
            url,
            params={
                "country": COUNTRY
            },
            headers={
                "X-API-Key": EGDATA_API_KEY
            },
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        payload = response.json()

        # Versioned EGData responses use:
        # { "data": {...}, "meta": {...} }
        data = payload.get("data", payload)

        current = data.get("currentPrice", {})
        price = current.get("price", {})

        if not price:
            raise ValueError(
                f"No current Epic price for {game['name']}"
            )

        currency = price.get("currencyCode")

        original_minor = price.get("originalPrice")
        current_minor = price.get("discountPrice")
        discount = price.get("discount")

        precision = price.get("precision", 2)

        if current_minor is None:
            raise ValueError(
                f"Epic current price missing for {game['name']}"
            )

        if original_minor is None:
            raise ValueError(
                f"Epic original price missing for {game['name']}"
            )

        divisor = 10 ** precision

        original_price = original_minor / divisor
        current_price = current_minor / divisor

        if discount is None:

            if original_price > 0:
                discount = round(
                    (
                        1 -
                        current_price / original_price
                    ) * 100
                )
            else:
                discount = 0

        store_url = store_config.get("store_url")

        if not store_url:
            raise ValueError(
                f"Epic store_url is missing for {game['name']}"
            )

        return normalize_price(
            name=game["name"],
            store="Epic Games",
            identifier=offer_id,
            currency=currency,
            original_price=original_price,
            current_price=current_price,
            discount=discount,
            url=store_url
        )


# ============================================================
# PROVIDER REGISTRY
# ============================================================

PROVIDERS = {
    "steam": SteamProvider(),
    "epic": EpicProvider()
}
