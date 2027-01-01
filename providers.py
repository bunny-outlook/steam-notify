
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
    store_key,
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
        "store_key": store_key.lower(),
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
            store_key="steam",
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

        # ----------------------------------------------------
        # Validate API key
        # ----------------------------------------------------

        if not EGDATA_API_KEY:
            raise RuntimeError(
                "EGDATA_API_KEY environment variable is missing"
            )

        offer_id = store_config.get("offer_id")

        if not offer_id:
            raise ValueError(
                f"Epic offer_id is missing for {game['name']}"
            )

        # ----------------------------------------------------
        # Request Epic price from EGData
        # ----------------------------------------------------

        url = (
            f"{EGDATA_API_URL.rstrip('/')}/offers/"
            f"{offer_id}/price"
        )

        response = SESSION.get(
            url,
            params={
                "country": COUNTRY
            },
            headers={
                "X-API-Key": EGDATA_API_KEY,
                "Accept": "application/json"
            },
            timeout=REQUEST_TIMEOUT
        )

        # ----------------------------------------------------
        # Handle HTTP errors
        # ----------------------------------------------------

        if response.status_code == 404:

            try:
                error_data = response.json()
            except ValueError:
                error_data = {}

            raise RuntimeError(
                f"Epic price/offer not found for {game['name']}: "
                f"{error_data.get('detail', response.text)}"
            )

        if response.status_code in (401, 403):

            raise RuntimeError(
                "EGData authentication failed. "
                "Check API key and offers:read permission."
            )

        response.raise_for_status()

        # ----------------------------------------------------
        # Parse JSON response
        # ----------------------------------------------------

        payload = response.json()

        data = payload.get("data", payload)

        if not isinstance(data, dict):
            raise ValueError(
                f"Unexpected EGData response for {game['name']}"
            )

        # ----------------------------------------------------
        # Extract price information
        #
        # Actual EGData response:
        #
        # data.originalPrice
        # data.discountPrice
        # data.currencyCode
        # data.precision
        #
        # IMPORTANT:
        # price.discount is NOT the discount percentage.
        # It contains the discounted price in minor units.
        # ----------------------------------------------------

        price = data.get("price") or {}

        currency = data.get(
            "currencyCode",
            price.get("currencyCode")
        )

        original_minor = data.get(
            "originalPrice",
            price.get("originalPrice")
        )

        current_minor = data.get(
            "discountPrice",
            price.get("discountPrice")
        )

        precision = data.get(
            "precision",
            price.get("precision", 2)
        )

        if not currency:
            raise ValueError(
                f"Currency missing in EGData response "
                f"for {game['name']}"
            )

        if original_minor is None:
            raise ValueError(
                f"Original price missing for {game['name']}"
            )

        if current_minor is None:
            raise ValueError(
                f"Current price missing for {game['name']}"
            )

        if (
            not isinstance(precision, int)
            or not 0 <= precision <= 6
        ):
            raise ValueError(
                f"Invalid price precision: {precision}"
            )

        # ----------------------------------------------------
        # Convert minor currency units to INR
        # ----------------------------------------------------

        divisor = 10 ** precision

        original_price = (
            original_minor / divisor
        )

        current_price = (
            current_minor / divisor
        )

        # ----------------------------------------------------
        # Extract actual discount percentage
        # ----------------------------------------------------

        discount = None

        applied_rules = data.get(
            "appliedRules",
            []
        )

        for rule in applied_rules:

            discount_setting = rule.get(
                "discountSetting",
                {}
            )

            percentage = discount_setting.get(
                "discountPercentage"
            )

            if percentage is not None:

                discount = percentage
                break

        # ----------------------------------------------------
        # Fallback discount calculation
        # ----------------------------------------------------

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

        discount = max(
            0,
            min(100, int(discount))
        )

        # ----------------------------------------------------
        # Validate store URL
        # ----------------------------------------------------

        store_url = store_config.get(
            "store_url"
        )

        if not store_url:
            raise ValueError(
                f"Epic store_url is missing for {game['name']}"
            )

        # ----------------------------------------------------
        # Return common price structure
        # ----------------------------------------------------

        return normalize_price(
            name=game["name"],
            store="Epic Games",
            store_key="epic",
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
