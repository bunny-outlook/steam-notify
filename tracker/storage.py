import json
from pathlib import Path
from typing import Any

from config import GAMES_FILE, HISTORY_FILE


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Invalid JSON in {path}: {error}") from error


def save_history(history: dict[str, Any]) -> None:
    """Save history atomically to avoid partial writes."""
    temp_path = HISTORY_FILE.with_suffix(".tmp")

    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(history, file, indent=2, ensure_ascii=False)
        file.flush()

    temp_path.replace(HISTORY_FILE)


def load_games() -> list[dict[str, Any]]:
    data = load_json(GAMES_FILE, {"games": []})
    games = data.get("games", [])

    if not isinstance(games, list):
        raise ValueError("'games' must be a list")

    return games
