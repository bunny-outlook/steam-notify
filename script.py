from config import HISTORY_FILE
from notifier import send_email
from tracker import (
    load_json,
    mark_alerts_as_sent,
    now,
    process_all_games,
    save_history,
)


def main() -> None:
    print("=" * 60)
    print("MULTI-STORE GAME PRICE TRACKER")
    print("=" * 60)
    print(f"Started: {now()}")

    # Start with an empty history if the file doesn't exist.
    history = load_json(HISTORY_FILE, {})
    alerts = []

    try:
        alerts = process_all_games(history)

        print()
        print("=" * 60)

        if alerts:
            print(f"{len(alerts)} new alert(s) found.")
            print("Sending one combined email...")

            # Email must succeed before marking alerts.
            send_email(alerts)
            mark_alerts_as_sent(alerts)

            print("All alerts marked as sent.")
        else:
            print("No new alerts.")

    except Exception as error:
        print(f"Tracker error: {error}")
        raise

    finally:
        # Save history even if email fails.
        save_history(history)

        print()
        print("=" * 60)
        print(f"Finished: {now()}")
        print("Price history saved.")
        print("=" * 60)


if __name__ == "__main__":
    main()
