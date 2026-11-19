"""Highscore list for Pizza Rush: the 5 best shifts per difficulty level.

Scores are saved in a small JSON file next to the game (highscores.json).
The best shift is the one with the highest profit; a better rating decides
when two shifts have the same profit.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import TypedDict

HIGHSCORE_FILE = Path(__file__).parent / "highscores.json"
TOP = 5  # how many scores are kept per level


class Score(TypedDict):
    profit: float
    rating: float
    delivered: int
    co2_kg: float
    seed: int
    date: str


def load_scores(path: Path | None = None) -> dict[str, list[Score]]:
    """All saved scores, by level. An empty dict if there is no file yet."""
    path = path or HIGHSCORE_FILE
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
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
    path = path or HIGHSCORE_FILE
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
    path.write_text(json.dumps(scores, indent=2))
    for place, score in enumerate(scores[level], start=1):
        if score is entry:
            return place
    return None


def top_scores(level: str, path: Path | None = None) -> list[Score]:
    return load_scores(path).get(level, [])
