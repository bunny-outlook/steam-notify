from typing import Any

from providers import PROVIDERS
from tracker.utils import history_key


def _validate_thresholds(game: dict[str, Any]) -> None:
    name = game["name"]
    target_discount = game.get("target_discount")
    max_price = game.get("max_price")

    if target_discount is None and max_price is None:
        raise ValueError(f"{name} needs target_discount or max_price")

    if target_discount is not None:
        if (
            isinstance(target_discount, bool)
            or not isinstance(target_discount, (int, float))
            or not 0 <= target_discount <= 100
        ):
            raise ValueError(f"Invalid target_discount for {name}")

    if max_price is not None:
        if (
            isinstance(max_price, bool)
            or not isinstance(max_price, (int, float))
            or max_price < 0
        ):
            raise ValueError(f"Invalid max_price for {name}")


def validate_games(games: list[dict[str, Any]]) -> None:
    seen_identifiers: dict[str, str] = {}

    for game in games:
        if not isinstance(game, dict):
            raise ValueError("Each game must be a JSON object")

        if not game.get("name"):
            raise ValueError("Game name is missing")

        _validate_thresholds(game)

        stores = game.get("stores", {})
        if not isinstance(stores, dict) or not stores:
            raise ValueError(f"No valid stores configured for {game['name']}")

        for store, store_config in stores.items():
            store = store.lower()

            if store not in PROVIDERS:
                raise ValueError(f"Unsupported store: {store}")

            if not isinstance(store_config, dict):
                raise ValueError(
                    f"Invalid {store} configuration: {game['name']}"
                )

            identifier = PROVIDERS[store].get_identifier(store_config)

            # Epic can be configured later.
            if store == "epic" and not identifier:
                continue

            if not identifier:
                raise ValueError(
                    f"Missing {store} identifier: {game['name']}"
                )

            key = history_key(store, identifier)
            if key in seen_identifiers:
                raise ValueError(
                    f"Duplicate {store} identifier {identifier}: "
                    f"{seen_identifiers[key]} and {game['name']}"
                )

            seen_identifiers[key] = game["name"]
