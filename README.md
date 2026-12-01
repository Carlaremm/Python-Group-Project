# Pizza Rush

> **Pitch:** Manage a pizza shop's kitchen and delivery fleet during a busy shift – deliver as many pizzas as possible before they go cold.

![Pizza Rush on Hard: road works and an accident close streets, vehicles drive around them](docs/screenshot.png)

## Team
- Carla
- Helene
- Linus

## The game
You run a pizzeria for one shift. Orders appear on a map of a Hamburg-like city (Altona, St. Pauli, Alster, Hafen …). You decide which baker bakes which pizza and which vehicle delivers which pizzas. Pizzas cool down over 30–40 minutes of game time (depending on the level), and payment depends on how warm they arrive. Random events disrupt the shift: traffic jams, rain, closed streets (road works, accidents) that force detours, a sick baker and rush hour. Bakers can also burn pizzas.

**Key decision:** batch orders for efficiency vs. dispatch immediately to keep pizzas warm.

At the end of the shift, a results screen shows pizzas delivered, profit, customer rating and CO₂, compared against a simple computer strategy.

## How to run
```bash
uv sync
uv run main.py            # play the game
uv run pytest             # run all 68 tests at once
uv run pytest -v          # the same, with every test name
uv run example_shift.py   # small example of the game logic
uv run web/build.py       # build the browser version and the website (web/site/)
uv run strategy.py        # computer plays one shift
```

## Play in the browser
The same Python files also run in the browser, without installing anything: the page loads Python (Pyodide) and pygame-ce from a CDN and starts `main.run()`.

1. `uv run web/build.py` copies all game files into one page, `web/pizza-rush.html`, and builds the project website in `web/site/` (both not in git, they are rebuilt from the code):
   - `index.html`: landing page (from `web/landing.html`) with the rules, levels, controls, team and a big "Play in the browser" button
   - `play.html`: the game, the same page as `web/pizza-rush.html`
   - `screenshot.png` and `fonts/` (Inter and its licence)
2. Open `web/pizza-rush.html` in Chrome, Firefox or Edge, or open `web/site/index.html` through a local server (`python3 -m http.server -d web/site`, then http://localhost:8000). The first start takes a few seconds.

**Online:** https://carlaremm.github.io/Python-Group-Project/ – the workflow `.github/workflows/pages.yml` runs `web/build.py` on GitHub after every push to `main` and publishes `web/site/` on GitHub Pages. One-time setup: the repository must be public, and under Settings > Pages the source must be "GitHub Actions".

Not every host works: a Claude artifact page blocks the downloads Pyodide needs (content security policy, `connect-src`), so the game stays on the loading screen there. We added error messages to the loading screen to find this out.

In the browser the highscores are kept in the browser's localStorage instead of `highscores.json`, and `Esc` and `F` do nothing (a web page cannot close itself; use the browser's own full screen instead). The page draws the game at double size (2560 × 1448) and the browser scales it to the window, so it stays sharp on high-resolution screens.

## Project structure
| File | Purpose | Owner | Status |
|------|---------|-------|--------|
| `logic.py` | Pizzas, temperature, bakers, vehicles, orders, shift, scoring | Carla | done |
| `test_logic.py` | 21 tests with hand-calculated expected values | Carla | done |
| `example_shift.py` | Shows how to use `logic.py` | Carla | done |
| `strategy.py` | Computer strategy (benchmark) and tips for the player | Carla | done |
| `test_strategy.py` | 8 tests for the computer strategy and the tips | Carla | done |
| `ui.py` | Game state for the screen: selection, trips, tips (no pygame) | Carla | done |
| `screen.py` | Drawing (pygame) at double resolution: start screen, city map with closures, side panel, results | Carla | done |
| `test_screen.py` | 7 tests: every screen is drawn, clicks, level buttons, double-click guard, fonts, mouse in a bigger window | Carla | done |
| `assets/fonts/` | Inter font (SIL Open Font License, see `OFL.txt`), reduced to the characters we use | Carla | done |
| `AGENTS.md`, `.vibe/skills/verify/` | Rules for AI agents in this repo, and a skill that checks a change before a commit | Carla | done |
| `test_ui.py` | 8 tests for map helpers, routes on the map, game actions and levels | Carla | done |
| `events.py` | Random events: traffic jam, rain, road works, accident, sick baker, rush hour | Carla | done |
| `test_events.py` | 10 tests for the events, including a detour around an accident | Carla | done |
| `roads.py` | Streets of the city: shortest route, detours around closed roads (breadth-first search) | Carla | done |
| `test_roads.py` | 5 tests for routes and detours | Carla | done |
| `highscores.py` | Top 5 per level, saved in `highscores.json` | Carla | done |
| `test_highscores.py` | 6 tests, each with its own temporary file or a fake browser storage | Carla | done |
| `main.py` | Game loop: keys, clicks, clock, saving highscores (start with `uv run main.py`) | Carla | done |
| `web/index.html` | Web page that runs the game in the browser (Pyodide + pygame-ce) | Carla | done |
| `web/build.py` | Puts all game files into one page (`web/pizza-rush.html`) and builds the website in `web/site/` | Carla | done |
| `web/landing.html` | Landing page of the project website, same colours and font as the game | Carla | done |
| `.github/workflows/pages.yml` | Builds the website and publishes it on GitHub Pages after every push to `main` | Carla | done |
| `test_build.py` | 3 tests: the website folder has the landing page, game, screenshot and fonts | Carla | done |
| `docs/screenshot.png` | Screenshot for this README | Carla | done |

`highscores.json` is created by the game and is not in git (see `.gitignore`), so every player keeps their own list.

## How to play
| Action | How |
|--------|-----|
| Choose an order to bake | Click a red order (on the map or in the list) |
| Bake it | Press `1` Fast, `2` Normal or `3` Careful (or click the baker) |
| Choose pizzas for a trip | Click green (ready) orders – the click order is the route order |
| Send them | Press `B` Bike, `M` Motorbike or `C` Car (or click the vehicle) |
| Pause / restart / quit | `P` / `R` / `Esc` |
| Full screen on / off | `F` (`Esc` leaves full screen) |
| Results screen | `R` same level again, `SPACE` back to the start screen |

The start screen explains the rules. Choose a level with `E`, `N`, `H` (or click it) and press SPACE. Orders come in during the first 60 game minutes, each in its own time slot, and the shift ends at minute 80.

| Level | Real seconds per game minute | Pizzas warm for | Orders | Events |
|-------|------------------------------|-----------------|--------|--------|
| Easy | 2.0 (shift ≈ 2.7 min) | 40 min | 8 + 3 rush hour, at most 5 blocks away | one of each |
| Normal | 1.5 (shift = 2 min) | 30 min | 10 + 3 rush hour, at most 6 blocks away | one of each |
| Hard | 1.5 (shift = 2 min) | 30 min | 13 + 4 rush hour, at most 7 blocks away | one of each + a second accident and traffic jam |

Hard is harder because of more orders and more closed streets, not because pizzas cool faster.

The levels are set in `LEVELS` in `ui.py`. After each shift the result is saved, and the results screen shows the top 5 of that level. The green tip box and the green frame around a button recommend a baker or vehicle. Orange bars under the map show active events. The results screen compares you with the computer strategy on the same shift.

## Events
Every shift has one of each event at a random time (same seed = same events; Hard has a second accident and traffic jam). A trip is affected by the events that are active when it leaves the shop.

| Event | Duration | Effect |
|-------|----------|--------|
| Traffic jam | 12 min | Car twice as slow, motorbike 20 % slower, bike not affected (grey cars on the map) |
| Rain | 15 min | Bike and motorbike 50 % slower (rain on the map) |
| Road works | 15 min | A street is closed for 3 blocks (red-white barrier, cones, yellow sign). Vehicles take the shortest detour |
| Accident | 10 min | A street is closed for 2 blocks (barrier and warning sign). Vehicles take the shortest detour |
| Sick baker | 15 min | One baker cannot bake |
| Rush hour | 12 min | 3 extra orders, at least 3 minutes apart |

Burnt pizzas are not a timed event: every baker has a burn risk (Fast 20 %, Normal 10 %, Careful 2 %).

**Detours:** without closures a vehicle drives across first, then up or down. If that way is closed it tries the other corner, and otherwise `roads.py` searches the shortest open way with a breadth-first search. Example: the road from (1, 0) to (2, 0) is closed, so the trip from the shop to (2, 0) takes 4 blocks instead of 2.

## Using the game logic (for the UI)
Everything the UI needs is in the `Shift` class in `logic.py`. The UI only calls these methods – all rules and money are handled there.

| What | Code | Returns |
|------|------|---------|
| Start a shift | `shift = Shift(seed=1)` | – |
| All orders | `shift.orders` | list of `Order` (`id`, `kind`, `address`, `placed_at`) |
| Bake a pizza | `shift.bake(order_id, "Fast", now)` | `True` = ready, `False` = burnt |
| Pizzas waiting at the shop | `shift.ready` | dict: order id → `Pizza` |
| Warmth of a pizza | `pizza.temperature(now)` | 0–100 (%) |
| Send a vehicle | `shift.dispatch("Car", [0, 1], now)` | list of payments (EUR), events included |
| Vehicle back at the shop? | `vehicle.busy_until <= now` | `True` / `False` |
| Bakers who are not sick | `shift.available_bakers(now)` | list of `Baker` |
| Active events | `active_events(shift.events, now)` (from `events.py`) | list of `Event` |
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
The font is Inter by Rasmus Andersson (SIL Open Font License 1.1); the licence is in `assets/fonts/OFL.txt`.

All game values (prices, ingredient cost of 3 EUR, baking times, speeds, trip costs, CO₂ per block) are our own assumptions for gameplay, not real data. They are tuned through playtesting.

## AI disclosure

### Tools
| Tool | Model | Where |
|------|-------|-------|
| Claude | Claude Opus 5.5 | claude.ai chat (planning, code, explanations) |
| Mistral Vibe | GLM-5.3 Flash (Mistral hosted) | Agent panel in Zed |
| Claude Code | Claude Opus 5.5 | Terminal in the project folder (explaining the project structure, git commands) |

### What we used AI for and what we verified
| Task | AI contribution | What we did and verified ourselves |
|------|-----------------|------------------------------------|
| Game idea | Claude suggested extra mechanics (batching vs. speed, temperature-based payment, scoring, Must/Should/Could scope) | Core idea (pizza delivery, 3 bakers, 3 vehicles, 3 pizzas, events, 20-minute rule) came from us; we chose which suggestions to keep |
| Approval request and game plan | Claude drafted the e-mail to the instructor and the game plan document | Edited and sent by us; approved by the instructor |
| Git and uv setup | Claude explained the steps (clone, `uv init`, `.gitignore`, commit, push) | Ran every command ourselves and checked the result on GitHub |
| `logic.py` | Claude wrote the code for pizzas, bakers, vehicles, orders and the shift | Went through every function; ran it on our laptop |
| `test_logic.py`, `test_strategy.py` | Claude wrote the 26 tests | Recalculated every expected value by hand (e.g. Salami ready at minute 6, arrives at 12, waited 6 of 30 minutes, 80 % warm, 12 EUR) |
| `strategy.py` | Claude wrote the computer strategy | Checked the vehicle choice rules and two delivery scenarios by hand |
| `example_shift.py` | Claude wrote the example for the UI team | Ran it and recalculated the output |
| `ui.py`, `main.py`, `test_ui.py` | Claude wrote the pygame interface and its tests, and let a simulated player test a full shift without a window | Played the game ourselves; recalculated the test values (e.g. bike to (2, 0) leaves at 6, arrives at 9, 85 % warm, 12 EUR) |
| Game balancing | Claude simulated 20 shifts per option (see below) | We decided: first faster vehicles, then after our own playtest slower game speed, 30-minute cool-down and fewer orders |
| Tips in the game | Claude wrote `recommend_baker` and `recommend_vehicle` and simulated a player who follows them | Idea for tips came from our playtest; recalculated the test cases by hand |
| Design (`screen.py`, `main.py`, `test_screen.py`) | Claude redesigned the screens: start screen, side panel with cards, city map with houses, pizza and vehicle icons, results with bars | We chose which parts to redesign after our playtest and checked every screen ourselves |
| Levels, highscores, pytest (`ui.py`, `highscores.py`, `main.py`, tests) | Claude wrote the levels, the highscore list and its tests, set up the tests for pytest and made the README screenshot; it simulated 20 shifts per level | We chose the features; checked the level values against the simulation and recalculated new test values by hand (e.g. Hard: Salami after 10 of 20 minutes = 50 % warm, 5 EUR) |
| Levels v2, closed streets, detailed map (`roads.py`, `events.py`, `ui.py`, `screen.py`, tests) | Claude wrote the route search, the closures, the new levels and the map drawing, and simulated 20 shifts per level | Ideas (new levels, closed streets, more map detail) came from our playtest; recalculated the detour tests by hand (e.g. 4 blocks * 1 min = 4 min for the bike) |
| High-resolution design (`screen.py`, `main.py`, `web/`) | Claude rewrote the drawing for double resolution with the Inter font, soft shadows, hover effects and full screen, and made the static map a cached picture | The wish for a nicer, sharper design was ours; we checked every screen and the frame time ourselves |
| Browser version (`web/`, `main.py`, `highscores.py`) | Claude made the game loop async, added browser storage for highscores and wrote the web page and build script | We tested the page in the browser ourselves |
| Project website (`web/landing.html`, `web/build.py`, `test_build.py`) | Claude Code wrote the landing page (colours from `screen.py`, level values from `ui.py`), extended the build script and wrote the tests; it checked the page in a local server on laptop and phone width | Idea and content of the website (sections, design, build) came from us; we read Claude Code's plan before it changed anything, opened `web/site/` locally and tried the landing page and the play button, and compared the level values with `LEVELS` in `ui.py` and the keys with `main.py` |
| Website online, loading bug (`.github/workflows/pages.yml`, `web/index.html`) | Claude Code wrote the GitHub Pages workflow and found why the game hung in the browser (the fonts were written to a folder that did not exist, error 44) and fixed it | We noticed that the game did not load in the browser and checked after the fix that it starts locally and on GitHub Pages; the wish to publish the website was ours |
| `events.py`, `test_events.py` | Claude wrote the events, connected them to the shift and the UI, and re-ran the balancing simulation | Event list came from our game plan; recalculated the test cases by hand (e.g. car in a traffic jam: 2 blocks * 2 min = 4 min) |
| Editor warnings | Mistral Vibe was asked to find the 3 type warnings and ran the tests | We did not use its result and fixed the warnings ourselves |
| `strategy.py` ruff warning | Claude Code found the B905 warning and added `strict=True` to `zip` | We checked that every pizza gets one arrival time and that the tests still pass |
| `AGENTS.md`, verify skill | Claude drafted the agent rules and the skill from the course template | We checked that every rule matches how we actually work |
| README | Claude drafted the structure and text | Checked that every statement matches what actually happened |

### Our rules for using AI
- We only commit code we can explain line by line.
- Every expected test value is calculated by hand, not taken from the AI.
- Git commands (commit, push) are run by us, not by the agent.
- Agent edits in Zed are reviewed before we keep them.

## What went wrong & where we stepped in
- **Folder instead of file:** `logic.py` was accidentally created as a folder – deleted it and created the file from the terminal.
- **Type warnings:** the editor flagged 3 warnings because `bake()` can return `None` (burnt pizza). Fixed by checking for `None` in the tests instead of changing the game logic.
- **Broken copy-paste:** pasting long code lines broke an f-string (`SyntaxError`). Switched to downloading complete files and limited lines to 88 characters.
- **Game balance:** with the first vehicle speeds, even the computer strategy lost money – pizzas went cold on the way. We let the computer play 20 shifts (seeds 1–20) for each option:

  | Change | Avg. profit (computer) | Avg. rating |
  |--------|------------------------|-------------|
  | Original (20 min cool-down, original speeds) | −36 EUR | 2.2 ★ |
  | Cool-down 30 min | −10 EUR | 2.9 ★ |
  | Cool-down 40 min | +9 EUR | 3.5 ★ |
  | Vehicles 25 % faster | −8 EUR | 3.0 ★ |
  | **Vehicles twice as fast (chosen)** | **+37 EUR** | **4.2 ★** |

  We kept the 20-minute cool-down from our original idea and halved all travel times. The computer now earns money, and a player can beat it by batching orders smartly.
- **Playtest feedback (our own first game):** too many orders too fast and the screen felt confusing; we also wanted more time before pizzas go cold. Changes:
  - Game speed halved: 2 real seconds per game minute
  - Cool-down 30 instead of 20 minutes
  - 8 instead of 12 orders, each in its own time slot (at least 3 minutes apart)
  - Tip box and green button frames that recommend a baker and a vehicle

  We checked the new values with 20 simulated shifts: the computer earns 45 EUR on average with 5.0 stars. A simulated player who follows the tips earns 51 EUR, beats the computer in 19 of 20 shifts and produces about half the CO₂.
- **Events added:** with all five events (and 3 extra rush hour orders) we simulated 20 shifts again: the computer earns 45 EUR on average with 4.5 stars; a player who follows the tips earns 57 EUR and wins 18 of 20 shifts.
- **Linter warnings:** Zed (Ruff) flagged `zip(times, times[1:])`. We used the stricter Ruff rule set on all files and fixed 18 findings, e.g. `itertools.pairwise()` for successive pairs, `zip(..., strict=True)` so lists of different length raise an error, and `raise AssertionError` instead of `assert False` in tests.
- **Redesign after playtest:** the screen felt confusing. We split drawing (`screen.py`) from game state (`ui.py`) and the game loop (`main.py`), and added a start screen with rules, cards in the side panel, status labels, pizza and vehicle icons, a city map with houses and parks, and a results screen with bars.
- **Difficulty levels checked by simulation** (20 shifts per level; the simulated player follows the tips but sends every pizza alone, so it is a bit weaker than the one above that batches 2 pizzas):

  | Level | Player (tips) | Computer | Player wins |
  |-------|---------------|----------|-------------|
  | Easy | 39 EUR, 5.0 ★ | 32 EUR, 5.0 ★ | 20 of 20 |
  | Normal | 52 EUR, 4.6 ★ | 45 EUR, 4.5 ★ | 14 of 20 |
  | Hard | 29 EUR, 3.9 ★ | 22 EUR, 3.8 ★ | 14 of 20 |
- **Levels v2 after playtest:** Easy was too slow and Hard not hard enough. Old Normal became Easy, old Hard became Normal, and the new Hard has more orders and more closed streets. Road works now really close streets (detours) instead of making all vehicles 25 % slower. Simulation with 20 shifts per level (player follows the tips and sends up to 2 pizzas per trip):

  | Level | Player (tips) | Computer | Player wins |
  |-------|---------------|----------|-------------|
  | Easy | 60 EUR, 4.8 ★ | 52 EUR, 4.7 ★ | 15 of 20 |
  | Normal | 47 EUR, 4.2 ★ | 29 EUR, 3.9 ★ | 18 of 20 |
  | Hard | 28 EUR, 3.5 ★ | −5 EUR, 3.1 ★ | 19 of 20 |

  On Hard the computer loses money because it never batches orders – exactly the point of the game.
- **Second playtest: too hard to keep up.** Vehicles are now a third faster (bike 1, motorbike 0.5, car 0.75 minutes per block), pizzas stay warm 10 minutes longer on every level, and customers live closer to the shop (at most 5 / 6 / 7 blocks on Easy / Normal / Hard). All test values were recalculated by hand.

  We also simulated a "human" player who needs a few seconds for every click (20 shifts per level, batching up to 2 pizzas):

  | Seconds per action | Easy | Normal | Hard |
  |--------------------|------|--------|------|
  | 3 s | wins 19 of 20 | wins 17 of 20 | wins 16 of 20 |
  | 5 s | wins 20 of 20 | wins 3 of 20 | wins 0 of 20 |

  Lesson: with these values the hard part is no longer driving or cooling but **how fast you can decide and click**. Easy can be won at a relaxed pace, Normal and Hard need quick decisions and batching.
- **"Sometimes I could not select a pizza" (third playtest).** We measured the frame time first: about 2 ms per frame, so the game itself never froze. The problem was the click handling:
  - In about half of all shifts two customers ordered from the **same crossing**, so one pizza lay hidden under the other and a click always selected the same one. Now every customer gets their own crossing.
  - A **double click** (or a shaky trackpad tap) selected a ready pizza and unselected it straight away. A second click on the same order within 0.35 s is now ignored.
  - **Trackpad scrolling** sends mouse-button events (buttons 4 and 5) that pygame reports like clicks. Only the left button counts now.
  - Clicks are now checked against the drawn pizza (24 px around it), not only against the grid cell. Clicking an order that is already on the way now shows a message instead of doing nothing, and the number pad keys 1–3 work as well.
- **Higher-quality design and resolution.** Our wish: a nicer design that is also sharp on high-resolution screens. Now everything is drawn at double size (2560 × 1448 pixels) and scaled to the window, with the Inter font, soft shadows under cards and buttons, a hand pointer and hover effects, and `F` for full screen. The first version needed 28 ms per frame (too close to the 33 ms for 30 frames per second). We measured that most time went into copying transparent pictures, so the background, the map and the empty panel cards are now drawn once and reused: 18 ms per frame in a normal window and 7 ms in the browser size. A new test checks that clicks still hit the right button when the window has a different size.
