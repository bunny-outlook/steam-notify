
import json
from datetime import datetime

from config import GAMES_FILE, HISTORY_FILE
from providers import PROVIDERS


# ============================================================
# GENERAL HELPERS
# ============================================================

def now():

    return datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def load_json(path, default):

    if not path.exists():
        return default

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Invalid JSON in {path}: {error}"
        ) from error


def save_history(history):

    temp_path = HISTORY_FILE.with_suffix(".tmp")

    with temp_path.open("w", encoding="utf-8") as file:

        json.dump(
            history,
            file,
            indent=2,
            ensure_ascii=False
        )

    temp_path.replace(HISTORY_FILE)


def load_games():

    data = load_json(
        GAMES_FILE,
        {"games": []}
    )

    games = data.get("games", [])

    if not isinstance(games, list):
        raise ValueError("'games' must be a list")

    return games


def history_key(store, identifier):

    return f"{store}:{identifier}"


# ============================================================
# VALIDATE CONFIGURATION
# ============================================================

def validate_games(games):

    seen_identifiers = {}

    for game in games:

        if not game.get("name"):
            raise ValueError("Game name is missing")

        if (
            game.get("target_discount") is None
            and game.get("max_price") is None
        ):
            raise ValueError(
                f"{game['name']} needs target_discount "
                "or max_price"
            )

        stores = game.get("stores", {})

        if not isinstance(stores, dict):
            raise ValueError(
                f"Invalid stores configuration: {game['name']}"
            )

        if not stores:
            raise ValueError(
                f"No stores configured: {game['name']}"
            )

        for store, store_config in stores.items():

            if store not in PROVIDERS:
                raise ValueError(
                    f"Unsupported store: {store}"
                )

            if not isinstance(store_config, dict):
                raise ValueError(
                    f"Invalid {store} configuration: {game['name']}"
                )

            identifier = (
                store_config.get("app_id")
                if store == "steam"
                else store_config.get("offer_id")
            )

            # An empty Epic offer ID means it is not configured yet.
            if store == "epic" and not identifier:
                continue

            if not identifier:
                raise ValueError(
                    f"Missing {store} identifier: {game['name']}"
                )

            key = history_key(store, identifier)

            if key in seen_identifiers:

                other_game = seen_identifiers[key]

                raise ValueError(
                    f"Duplicate {store} identifier {identifier}: "
                    f"{other_game} and {game['name']}"
                )

            seen_identifiers[key] = game["name"]


# ============================================================
# UPDATE PRICE HISTORY
# ============================================================

def update_price_history(history, game, price_data):

    key = history_key(
        price_data["store_key"],
        price_data["identifier"]
    )

    timestamp = now()

    current_price = price_data["current_price"]
    current_discount = price_data["discount"]

    # First observation.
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
            "last_alerted_discount": None
        }

        return True

    record = history[key]

    record["name"] = game["name"]
    record["store"] = price_data["store"]
    record["currency"] = price_data["currency"]

    new_low = False

    # Lowest price.
    if (
        record.get("lowest_price") is None
        or current_price < record["lowest_price"]
    ):

        record["lowest_price"] = current_price
        record["lowest_discount"] = current_discount
        record["lowest_price_date"] = timestamp

        new_low = True

    # Highest discount.
    if (
        record.get("highest_discount") is None
        or current_discount > record["highest_discount"]
    ):

        record["highest_discount"] = current_discount

    record["last_checked"] = timestamp

    # Backward-compatible fields.
    record.setdefault("alert_active", False)
    record.setdefault("last_alert_date", None)
    record.setdefault("last_alerted_price", None)
    record.setdefault("last_alerted_discount", None)

    return new_low


# ============================================================
# CHECK ALERT CONDITIONS
#
# Discount >= target_discount
#
# OR
#
# Current price <= max_price
# ============================================================

def check_conditions(game, price_data):

    reasons = []

    current_price = price_data["current_price"]
    current_discount = price_data["discount"]

    target_discount = game.get("target_discount")
    max_price = game.get("max_price")

    if (
        target_discount is not None
        and current_discount >= target_discount
    ):

        reasons.append(
            f"Discount is {current_discount}% "
            f"(target: {target_discount}%)"
        )

    if (
        max_price is not None
        and current_price <= max_price
    ):

        reasons.append(
            f"Price is ₹{current_price:,.2f} "
            f"(maximum: ₹{max_price:,.2f})"
        )

    return bool(reasons), reasons


# ============================================================
# CHECK WHETHER A NEW ALERT IS REQUIRED
# ============================================================

def should_send_new_alert(history, price_data):

    if not history.get("alert_active", False):
        return True

    last_price = history.get("last_alerted_price")
    last_discount = history.get("last_alerted_discount")

    current_price = price_data["current_price"]
    current_discount = price_data["discount"]

    if (
        last_discount is not None
        and current_discount > last_discount
    ):
        return True

    if (
        last_price is not None
        and current_price < last_price
    ):
        return True

    return False


# ============================================================
# PROCESS ONE STORE
# ============================================================

def process_store(game, store, store_config, history):

    # Skip stores without an assigned offer ID.
    if store == "epic" and not store_config.get("offer_id"):

        print(
            f"Epic not configured yet for {game['name']}"
        )

        return None

    provider = PROVIDERS[store]

    print()
    print("-" * 60)
    print(f"Game: {game['name']}")
    print(f"Store: {store.upper()}")

    # Fetch current price.
    try:

        price_data = provider.get_price(
            game,
            store_config
        )

        if price_data is None:

            print("No price information available.")

            return None

    except Exception as error:

        print(f"Store request failed: {error}")

        return None

    # Display price.
    print(
        f"Original price: "
        f"₹{price_data['original_price']:,.2f}"
    )

    print(
        f"Current price: "
        f"₹{price_data['current_price']:,.2f}"
    )

    print(
        f"Discount: {price_data['discount']}%"
    )

    # Update history.
    update_price_history(
        history,
        game,
        price_data
    )

    key = history_key(
        store,
        price_data["identifier"]
    )

    record = history[key]

    print(
        f"Lowest observed: "
        f"₹{record['lowest_price']:,.2f}"
    )

    print(
        f"Highest observed discount: "
        f"{record['highest_discount']}%"
    )

    # Evaluate conditions.
    should_alert, reasons = check_conditions(
        game,
        price_data
    )

    if not should_alert:

        print("No alert condition reached.")

        # Reset only when BOTH conditions are false.
        if record.get("alert_active", False):

            print("Alert condition cleared. Resetting.")

            record["alert_active"] = False
            record["last_alert_date"] = None
            record["last_alerted_price"] = None
            record["last_alerted_discount"] = None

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
        "reasons": reasons
    }


# ============================================================
# PROCESS ALL GAMES AND STORES
# ============================================================

def process_all_games(history):

    games = load_games()

    validate_games(games)

    all_alerts = []

    for game in games:

        print()
        print("=" * 60)
        print(f"PROCESSING: {game['name']}")
        print("=" * 60)

        for store, store_config in game["stores"].items():

            alert = process_store(
                game,
                store,
                store_config,
                history
            )

            if alert is not None:
                all_alerts.append(alert)

    return all_alerts


# ============================================================
# MARK ALERTS AS SENT
# ============================================================

def mark_alerts_as_sent(alerts):

    timestamp = now()

    for item in alerts:

        history = item["history"]
        price_data = item["price_data"]

        history["alert_active"] = True

        history["last_alert_date"] = timestamp

        history["last_alerted_price"] = (
            price_data["current_price"]
        )

        history["last_alerted_discount"] = (
            price_data["discount"]
        )
