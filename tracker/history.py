from typing import Any

from tracker.utils import history_key, now


def update_price_history(
    history: dict[str, Any],
    game: dict[str, Any],
    price_data: dict[str, Any],
) -> bool:
    """Update lowest price and highest discount. Returns True on new low."""
    store = price_data["store_key"].lower()
    identifier = str(price_data["identifier"])
    key = history_key(store, identifier)

    timestamp = now()
    current_price = float(price_data["current_price"])
    current_discount = int(price_data["discount"])

    if key not in history:
        history[key] = {
            "name": game["name"],
            "store": price_data["store"],
            "currency": price_data["currency"],
            "lowest_price": current_price,
            "lowest_discount": current_discount,
            "lowest_price_date": timestamp,
            "highest_discount": current_discount,
            "last_checked": timestamp,
            "alert_active": False,
            "last_alert_date": None,
            "last_alerted_price": None,
            "last_alerted_discount": None,
        }
        return True

    record = history[key]
    record["name"] = game["name"]
    record["store"] = price_data["store"]
    record["currency"] = price_data["currency"]

    new_low = False
    lowest_price = record.get("lowest_price")
    if lowest_price is None or current_price < float(lowest_price):
        record["lowest_price"] = current_price
        record["lowest_discount"] = current_discount
        record["lowest_price_date"] = timestamp
        new_low = True

    highest_discount = record.get("highest_discount")
    if highest_discount is None or current_discount > int(highest_discount):
        record["highest_discount"] = current_discount

    record["last_checked"] = timestamp

    # Backward compatibility.
    record.setdefault("alert_active", False)
    record.setdefault("last_alert_date", None)
    record.setdefault("last_alerted_price", None)
    record.setdefault("last_alerted_discount", None)

    return new_low


def reset_alert_state(record: dict[str, Any]) -> None:
    record["alert_active"] = False
    record["last_alert_date"] = None
    record["last_alerted_price"] = None
    record["last_alerted_discount"] = None


def mark_alerts_as_sent(alerts: list[dict[str, Any]]) -> None:
    timestamp = now()

    for item in alerts:
        record = item["history"]
        price_data = item["price_data"]

        record["alert_active"] = True
        record["last_alert_date"] = timestamp
        record["last_alerted_price"] = price_data["current_price"]
        record["last_alerted_discount"] = price_data["discount"]
