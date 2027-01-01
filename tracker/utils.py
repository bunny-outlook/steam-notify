from datetime import datetime
from typing import Any


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def history_key(store: str, identifier: Any) -> str:
    """Generate a unique key for each store and game."""
    return f"{str(store).lower()}:{str(identifier)}"


def format_price(price: float) -> str:
    return f"₹{price:,.2f}"
