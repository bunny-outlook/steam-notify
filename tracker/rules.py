from typing import Any

from tracker.utils import format_price


def check_conditions(
    game: dict[str, Any],
    price_data: dict[str, Any],
) -> tuple[bool, list[str]]:
    reasons: list[str] = []

    current_price = price_data["current_price"]
    current_discount = price_data["discount"]

    target_discount = game.get("target_discount")
    max_price = game.get("max_price")

    if target_discount is not None and current_discount >= target_discount:
        reasons.append(
            f"Discount is {current_discount}% (target: {target_discount}%)"
        )

    if max_price is not None and current_price <= max_price:
        reasons.append(
            f"Price is {format_price(current_price)} "
            f"(maximum: {format_price(max_price)})"
        )

    return bool(reasons), reasons


def should_send_new_alert(
    record: dict[str, Any],
    price_data: dict[str, Any],
) -> bool:
    if not record.get("alert_active", False):
        return True

    last_price = record.get("last_alerted_price")
    last_discount = record.get("last_alerted_discount")

    if last_discount is not None and price_data["discount"] > last_discount:
        return True

    if last_price is not None and price_data["current_price"] < last_price:
        return True

    return False
