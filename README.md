# Pizza Rush

> **Pitch:** Manage a pizza shop's kitchen and delivery fleet during a busy shift – deliver as many pizzas as possible before they go cold.

## Team
- Carla
- Helene
- Linus

## The game
You run a pizzeria for one shift. Orders appear on a grid city map. You decide which baker bakes which pizza and which vehicle delivers which pizzas. Pizzas cool down over 20 minutes of game time, and payment depends on how warm they arrive. Random events (traffic jams, burnt pizzas, detours, rain, rush hour) disrupt the shift.

**Key decision:** batch orders for efficiency vs. dispatch immediately to keep pizzas warm.

At the end of the shift, a results screen shows pizzas delivered, profit, customer rating and CO₂, compared against a simple computer strategy.

## How to run
```bash
uv sync
uv run main.py            # the game (UI in progress)
uv run test_logic.py      # all logic tests
uv run example_shift.py   # small example of the game logic
```

## Project structure
| File | Purpose | Owner | Status |
|------|---------|-------|--------|
| `logic.py` | Pizzas, temperature, bakers, vehicles, orders, shift, scoring | Carla | done |
| `test_logic.py` | 17 tests with hand-calculated expected values | Carla | done |
| `example_shift.py` | Shows how to use `logic.py` | Carla | done |
| `ui.py` | Map, vehicles, screens (pygame) | _tbd_ | open |
| `events.py` | Random events | _tbd_ | open |
| `main.py` | Starts the game, connects all parts | all | open |

## Using the game logic (for the UI)
Everything the UI needs is in the `Shift` class in `logic.py`. The UI only calls these methods – all rules and money are handled there.

| What | Code | Returns |
|------|------|---------|
| Start a shift | `shift = Shift(seed=1)` | – |
| All orders | `shift.orders` | list of `Order` (`id`, `kind`, `address`, `placed_at`) |
| Bake a pizza | `shift.bake(order_id, "Fast", now)` | `True` = ready, `False` = burnt |
| Pizzas waiting at the shop | `shift.ready` | dict: order id → `Pizza` |
| Warmth of a pizza | `pizza.temperature(now)` | 0–100 (%) |
| Send a vehicle | `shift.dispatch("Car", [0, 1], now)` | list of payments (EUR) |
| Vehicle back at the shop? | `vehicle.busy_until <= now` | `True` / `False` |
| Final score | `shift.result()` | delivered, burnt, profit, rating, co2_kg |

- Bakers: `"Fast"`, `"Normal"`, `"Careful"` · Vehicles: `"Bike"`, `"Motorbike"`, `"Car"`
- The pizzeria is at `(0, 0)`. Addresses are grid points from `(-5, -5)` to `(5, 5)`.
- `now` is the current game minute. Invalid actions (baking before the order, sending pizzas still in the oven, too many pizzas for a vehicle) raise a `ValueError` – the UI should catch it and show a message.
- See `example_shift.py` for a complete example.

## Scope
- **Must:** 1 baker, 1 vehicle, orders on a grid map, temperature, scoring
- **Should:** 3 bakers, 3 vehicles, 3 pizza types, events, results screen
- **Could:** computer strategy comparison, thermo box upgrade, highscore table

## Assumptions
All game values (prices, ingredient cost of 3 EUR, baking times, speeds, trip costs, CO₂ per block) are our own assumptions for gameplay, not real data. They are tuned through playtesting.

## AI disclosure
| Tool | What we used it for | What we verified ourselves |
|------|---------------------|----------------------------|
| Claude (claude.ai) | Refining the game concept, project plan, README structure | Concept agreed in the group, approved by the instructor |
| Claude (claude.ai) | Code for `logic.py`, `test_logic.py`, `example_shift.py` | All expected test values calculated by hand; went through every function |
| Mistral Vibe (Zed) | Asked it to find the 3 editor type warnings | Did not use its result; fixed them ourselves (see below) |

## What went wrong & where we stepped in
- **Folder instead of file:** `logic.py` was accidentally created as a folder – deleted it and created the file from the terminal.
- **Type warnings:** the editor flagged 3 warnings because `bake()` can return `None` (burnt pizza). Fixed by checking for `None` in the tests instead of changing the game logic.
- **Broken copy-paste:** pasting long code lines broke an f-string (`SyntaxError`). Switched to downloading complete files and limited lines to 88 characters.
- **Game balance:** `example_shift.py` showed that pizzas easily go cold (car trip to a far address + slow baker → 0 EUR). Values need tuning in playtests.
