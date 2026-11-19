"""Highscore list for Pizza Rush: the 5 best shifts per difficulty level.

Scores are saved in a small JSON file next to the game (highscores.json).
In the browser there is no file: the scores go to the browser's localStorage.
The best shift is the one with the highest profit; a better rating decides
when two shifts have the same profit.
"""

import importlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import TypedDict

HIGHSCORE_FILE = Path(__file__).parent / "highscores.json"
TOP = 5  # how many scores are kept per level
WEB = sys.platform == "emscripten"  # True when the game runs in the browser
STORAGE_KEY = "pizza-rush-highscores"  # name in the browser's localStorage
_memory: dict[str, str] = {}  # fallback if the browser blocks localStorage


class Score(TypedDict):
    profit: float
    rating: float
    delivered: int
    co2_kg: float
    seed: int
    date: str


def read_text(path: Path | None) -> str | None:
    """Saved text from the file, or from localStorage in the browser."""
    if path is None and WEB:
        try:
            value = importlib.import_module("js").localStorage.getItem(STORAGE_KEY)
            return None if value is None else str(value)
        except Exception:  # storage blocked (e.g. private window)
            return _memory.get(STORAGE_KEY)
    path = path or HIGHSCORE_FILE
    return path.read_text() if path.exists() else None


def write_text(path: Path | None, text: str) -> None:
    if path is None and WEB:
        try:
            importlib.import_module("js").localStorage.setItem(STORAGE_KEY, text)
        except Exception:
            _memory[STORAGE_KEY] = text
        return
    (path or HIGHSCORE_FILE).write_text(text)


def load_scores(path: Path | None = None) -> dict[str, list[Score]]:
    """All saved scores, by level. An empty dict if nothing is saved yet."""
    text = read_text(path)
    if text is None:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}  # broken file: start a new list instead of crashing


def add_score(
    level: str,
    result: dict[str, float],
    seed: int,
    path: Path | None = None,
    when: datetime | None = None,
) -> int | None:
    """Save a finished shift. Returns its place (1-5) or None if not in the top 5."""
    scores = load_scores(path)
    entry: Score = {
        "profit": round(result["profit"], 2),
        "rating": result["rating"],
        "delivered": int(result["delivered"]),
        "co2_kg": round(result["co2_kg"], 1),
        "seed": seed,
        "date": (when or datetime.now()).strftime("%d.%m.%Y %H:%M"),
    }
    board = [*scores.get(level, []), entry]
    board.sort(key=lambda s: (s["profit"], s["rating"]), reverse=True)
    scores[level] = board[:TOP]
    write_text(path, json.dumps(scores, indent=2))
    for place, score in enumerate(scores[level], start=1):
        if score is entry:
            return place
    return None


def top_scores(level: str, path: Path | None = None) -> list[Score]:
    return load_scores(path).get(level, [])
