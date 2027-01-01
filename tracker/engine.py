from typing import Any, Optional

from providers import PROVIDERS
from tracker.history import reset_alert_state, update_price_history
from tracker.rules import check_conditions, should_send_new_alert
from tracker.storage import load_games
from tracker.utils import format_price, history_key
from tracker.validator import validate_games

REQUIRED_PRICE_FIELDS = (
    "name",
    "store",
    "store_key",
    "identifier",
    "currency",
    "original_price",
    "current_price",
    "discount",
    "url",
)


def _validate_price_data(price_data: dict[str, Any], store: str) -> None:
    for field in REQUIRED_PRICE_FIELDS:
        if field not in price_data:
            raise ValueError(f"Provider missing field: {field}")

    if price_data["store_key"].lower() != store:
        raise ValueError(f"Unexpected store key: {price_data['store_key']}")

    if not 0 <= price_data["discount"] <= 100:
        raise ValueError(f"Invalid discount: {price_data['discount']}")


def process_store(
    game: dict[str, Any],
    store: str,
    store_config: dict[str, Any],
    history: dict[str, Any],
) -> Optional[dict[str, Any]]:
    store = store.lower()

    if store == "epic" and not store_config.get("offer_id"):
        print(f"Epic not configured yet for {game['name']}")
        return None

    provider = PROVIDERS.get(store)
    if provider is None:
        print(f"Unsupported store: {store}")
        return None

    print()
    print("-" * 60)
    print(f"Game: {game['name']}")
    print(f"Store: {store.upper()}")

    try:
        price_data = provider.get_price(game, store_config)
        if price_data is None:
            print("No price information available.")
            return None

        _validate_price_data(price_data, store)
    except Exception as error:
        print(f"Store request failed: {error}")
        return None

    print(f"Original price: {format_price(price_data['original_price'])}")
    print(f"Current price: {format_price(price_data['current_price'])}")
    print(f"Discount: {price_data['discount']}%")

    key = history_key(price_data["store_key"], price_data["identifier"])
    new_low = update_price_history(history, game, price_data)

    # Retrieve AFTER updating history to avoid KeyError on first run.
    record = history[key]

    if new_low:
        print("New lowest observed price!")

    print(f"Lowest observed: {format_price(record['lowest_price'])}")
    print(f"Highest observed discount: {record['highest_discount']}%")

    should_alert, reasons = check_conditions(game, price_data)

    if not should_alert:
        print("No alert condition reached.")
        if record.get("alert_active", False):
            print("Alert condition cleared. Resetting.")
            reset_alert_state(record)
        return None

    print("Alert condition reached!")
    for reason in reasons:
        print(f"  ✓ {reason}")

    if not should_send_new_alert(record, price_data):
        print("Already alerted for this price/discount.")
        return None

    print("New alert required.")

    return {
        "game": game,
        "price_data": price_data,
        "history": record,
        "reasons": reasons,
    }


def process_all_games(history: dict[str, Any]) -> list[dict[str, Any]]:
    games = load_games()
    validate_games(games)

    all_alerts: list[dict[str, Any]] = []

    for game in games:
        print()
        print("=" * 60)
        print(f"PROCESSING: {game['name']}")
        print("=" * 60)

        for store, store_config in game["stores"].items():
            try:
                alert = process_store(game, store, store_config, history)
                if alert is not None:
                    all_alerts.append(alert)
            except Exception as error:
                print(f"Tracker error for {game['name']} ({store}): {error}")
                continue

    return all_alerts
