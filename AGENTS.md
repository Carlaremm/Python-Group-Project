# AGENTS.md

Rules for AI coding agents (Claude, Mistral Vibe, Zed agent) working in this repository.

## Project
Pizza Rush: a pygame game for the course "Programming with Python". The player runs one
shift of a Hamburg pizzeria: bakers, delivery vehicles, pizza temperature, events
(traffic jam, rain, road works, accident, sick baker, rush hour) and a computer opponent.
Team: Carla, Helene, Linus.

## Tools
- Python 3.12, managed with `uv` (`uv sync`, `uv run main.py`)
- pygame (desktop), pygame-ce + Pyodide (browser version in `web/`)
- pytest for tests (`uv run pytest`)
- Ruff for linting, basedpyright for type checks

## Structure
- `logic.py` rules (no pygame), `events.py`, `roads.py`, `strategy.py`
- `ui.py` game state for the screen (no pygame)
- `screen.py` drawing only, `main.py` game loop
- `highscores.py` highscore list (file or browser storage)
- `test_*.py` one test file per module

Keep the rules free of pygame: drawing belongs in `screen.py`, game rules in `logic.py`.

## Style
- English names and comments, simple code a beginner can read and explain
- `snake_case` for functions and variables, `CamelCase` for classes, `UPPER_CASE` for constants
- Type hints on every function, a short docstring on every module and class
- Lines at most 88 characters (a copy-paste line break caused a SyntaxError once)
- Before committing: `uv run pytest`, `ruff check --select RUF,E,F,W,B,UP,I .` and
  basedpyright must report no errors

## Rules
- Any AI use lands in the README section "AI disclosure": tool, what it did, what we verified
- Expected test values are calculated by hand and written in a comment next to the test
- Only commit code a team member can explain line by line
- Small commits with meaningful messages; humans commit and push, not the agent
- Never force-push, never commit `highscores.json`, `.venv/` or built web pages
- Game values (prices, speeds, times) are assumptions; change them only after a playtest
  or a simulation, and document the reason in the README
