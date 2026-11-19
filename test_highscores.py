"""Tests for highscores.py. Each test uses its own temporary file."""

import tempfile
from datetime import datetime
from pathlib import Path

from highscores import add_score, load_scores, top_scores

WHEN = datetime(2026, 11, 19, 18, 0)


def result(profit: float, rating: float = 4.0) -> dict[str, float]:
    return {"profit": profit, "rating": rating, "delivered": 8, "co2_kg": 5.0}


def test_no_file_yet():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scores.json"
        assert load_scores(path) == {}
        assert top_scores("Normal", path) == []


def test_ranking_and_top_five():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scores.json"
        assert add_score("Normal", result(20), seed=1, path=path, when=WHEN) == 1
        assert add_score("Normal", result(50), seed=1, path=path, when=WHEN) == 1
        assert add_score("Normal", result(30), seed=1, path=path, when=WHEN) == 2
        for profit in (40, 45, 10):  # 6 scores in total
            add_score("Normal", result(profit), seed=1, path=path, when=WHEN)
        profits = [score["profit"] for score in top_scores("Normal", path)]
        assert profits == [50, 45, 40, 30, 20]  # only the best 5, best first
        assert add_score("Normal", result(5), seed=1, path=path, when=WHEN) is None


def test_levels_are_separate():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scores.json"
        add_score("Easy", result(99), seed=1, path=path, when=WHEN)
        assert add_score("Hard", result(10), seed=1, path=path, when=WHEN) == 1
        assert len(top_scores("Easy", path)) == 1
        assert top_scores("Hard", path)[0]["date"] == "19.11.2026 18:00"


def test_same_profit_better_rating_wins():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scores.json"
        add_score("Normal", result(30, rating=4.0), seed=1, path=path, when=WHEN)
        assert add_score("Normal", result(30, rating=4.5), seed=1, path=path) == 1


def test_broken_file():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scores.json"
        path.write_text("this is not json")
        assert load_scores(path) == {}
        assert add_score("Normal", result(10), seed=1, path=path, when=WHEN) == 1


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
