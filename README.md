# Python-Group-Project
# Pizza Rush

> **Pitch:** Manage a pizza shop's kitchen and delivery fleet during a busy shift – deliver as many pizzas as possible before they go cold.

## Team
- Carla Remmele
- Helene Iden 
- Linus Spruth

## The game
You run a pizzeria for one shift. Orders appear on a grid city map. You decide which baker bakes which pizza and which vehicle delivers which pizzas. Pizzas cool down over 20 minutes of game time, and payment depends on how warm they arrive. Random events (traffic jams, burnt pizzas, detours, rain, rush hour) disrupt the shift.

**Key decision:** batch orders for efficiency vs. dispatch immediately to keep pizzas warm.

At the end of the shift, a results screen shows pizzas delivered, profit, customer rating and CO₂, compared against a simple computer strategy.

## How to run
```bash
uv sync
uv run main.py
```

## Project structure
| File | Purpose | Owner |
|------|---------|-------|
| `main.py` | Starts the game, connects all parts | all |
| `logic.py` | Pizzas, temperature, bakers, payment, scoring | Carla |
| `ui.py` | Map, vehicles, screens (pygame) | _tbd_ |
| `events.py` | Random events | _tbd_ |
| `test_logic.py` | Checks logic against hand-calculated cases | _tbd_ |

## Scope
- **Must:** 1 baker, 1 vehicle, orders on a grid map, temperature, scoring
- **Should:** 3 bakers, 3 vehicles, 3 pizza types, events, results screen
- **Could:** computer strategy comparison, thermo box upgrade, highscore table

## Assumptions
All game values (prices, baking times, speeds, costs) are our own assumptions for gameplay, not real data. They are tuned through playtesting.

## AI disclosure
| Tool | What we used it for | What we verified ourselves |
|------|---------------------|----------------------------|
| Claude (claude.ai) | Refining the game concept, project plan, README structure | Concept agreed in the group, approved by the instructor |
| Claude (claude.ai) | First version of `logic.py` and `test_logic.py` (pizza temperature, payment) | All expected test values calculated by hand |

## What went wrong & where we stepped in
- _Notes for the demo – fill in as we go._
