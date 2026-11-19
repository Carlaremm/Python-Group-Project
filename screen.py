"""Drawing for Pizza Rush: start screen, city map, side panel and results.

Only drawing happens here. What the player clicks is passed on to the Game
in ui.py, which passes it to the rules in logic.py.
"""

import pygame

from events import active_events
from logic import SHOP, Vehicle
from ui import (
    CELL,
    END_MINUTE,
    GRID,
    LEVELS,
    MAP_SIZE,
    MARGIN,
    SHIFT_MINUTES,
    Game,
    grid_to_pixel,
    pixel_to_grid,
    position_at,
)

# ---------- layout ----------
WIDTH, HEIGHT = 1280, MARGIN + MAP_SIZE + 84
PANEL_X = MARGIN * 2 + MAP_SIZE
PANEL_W = WIDTH - PANEL_X - MARGIN

# ---------- colours (red, green, blue) ----------
CREAM = (250, 246, 238)
CARD = (255, 255, 255)
BORDER = (230, 222, 208)
INK = (45, 40, 38)
MUTED = (140, 132, 124)
TOMATO = (214, 69, 52)
BASIL = (76, 153, 92)
CHEESE = (240, 170, 60)
SKY = (66, 120, 200)
GROUND = (232, 226, 214)
ROAD = (214, 208, 198)
HOUSE = (244, 239, 229)
PARK = (214, 230, 204)
RAIN_GROUND = (216, 228, 242)
RAIN_DROP = (140, 170, 215)
TIP_BOX = (226, 243, 230)
EVENT_BOX = (253, 234, 208)
CRUST = (225, 172, 100)
CHEESE_TOP = (250, 214, 120)
PEPPERONI = (196, 60, 42)

STATUS_COLOUR = {"waiting": TOMATO, "oven": CHEESE, "ready": BASIL, "on way": SKY}
STATUS_LABEL = {
    "waiting": "to bake",
    "oven": "in oven",
    "ready": "ready",
    "on way": "on the way",
}
BAKER_KEY = {"Fast": "1", "Normal": "2", "Careful": "3"}
VEHICLE_KEY = {"Bike": "B", "Motorbike": "M", "Car": "C"}
LEVEL_KEY = {"Easy": "E", "Normal": "N", "Hard": "H"}
LEVEL_COLOUR = {"Easy": BASIL, "Normal": CHEESE, "Hard": TOMATO}


class Screen:
    """Draws the game and remembers where the clickable things are."""

    def __init__(self, surface: pygame.Surface):
        self.surface = surface
        self.fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self.buttons: list[tuple[pygame.Rect, str, str]] = []  # rect, kind, value

    # ---------- small drawing tools ----------
    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        if (size, bold) not in self.fonts:
            self.fonts[(size, bold)] = pygame.font.SysFont(None, size, bold=bold)
        return self.fonts[(size, bold)]

    def text(
        self,
        words: str,
        x: float,
        y: float,
        colour=INK,
        size: int = 22,
        bold: bool = False,
        center: bool = False,
    ) -> int:
        """Write text and return its width in pixels."""
        image = self.font(size, bold).render(words, True, colour)
        if center:
            x -= image.get_width() / 2
        self.surface.blit(image, (x, y))
        return image.get_width()

    def card(self, rect: pygame.Rect, title: str = "", hint: str = "") -> None:
        pygame.draw.rect(self.surface, CARD, rect, border_radius=12)
        pygame.draw.rect(self.surface, BORDER, rect, 2, border_radius=12)
        if title:
            width = self.text(title, rect.x + 16, rect.y + 12, size=24, bold=True)
            if hint:
                self.text(hint, rect.x + 26 + width, rect.y + 15, MUTED, 18)

    def pill(self, words: str, x: int, y: int, colour) -> int:
        """Small coloured label with white text. Returns its width."""
        image = self.font(17, True).render(words, True, CARD)
        rect = pygame.Rect(x, y, image.get_width() + 16, 20)
        pygame.draw.rect(self.surface, colour, rect, border_radius=10)
        self.surface.blit(image, (x + 8, y + 4))
        return rect.width

    def button(
        self,
        rect: pygame.Rect,
        title: str,
        subtitle: str,
        kind: str,
        value: str,
        tip: bool = False,
        off: bool = False,
    ) -> None:
        fill = (246, 244, 240) if off else CARD
        pygame.draw.rect(self.surface, fill, rect, border_radius=10)
        if tip:  # recommended: thick green frame and a star
            pygame.draw.rect(self.surface, BASIL, rect, 3, border_radius=10)
            self.text("TIP", rect.right - 34, rect.y + 6, BASIL, 16, True)
        else:
            pygame.draw.rect(self.surface, BORDER, rect, 2, border_radius=10)
        colour = MUTED if off else INK
        self.text(title, rect.x + 12, rect.y + 7, colour, 22, True)
        self.text(subtitle, rect.x + 12, rect.y + 28, MUTED, 17)
        self.buttons.append((rect, kind, value))

    # ---------- whole screens ----------
    def draw(self, game: Game, started: bool) -> None:
        self.buttons = []
        self.surface.fill(CREAM)
        if not started:
            self.draw_start(game)
        elif game.finished:
            self.draw_results(game)
        else:
            self.draw_map(game)
            self.draw_events(game)
            self.draw_panel(game)
        pygame.display.flip()

    def draw_start(self, game: Game) -> None:
        centre = WIDTH // 2
        self.draw_pizza(centre - 190, 74, BASIL, size=1.8)
        self.text("Pizza Rush", centre + 30, 44, TOMATO, 84, True, center=True)
        self.text(
            "Run the kitchen and the delivery fleet of a Hamburg pizzeria "
            "for one busy shift.",
            centre,
            128,
            MUTED,
            26,
            center=True,
        )
        steps = [
            (
                "1  Bake",
                TOMATO,
                [
                    "Click a red order, then",
                    "press 1, 2 or 3 for a baker.",
                    "Fast burns 20 %, Careful 2 %.",
                ],
            ),
            (
                "2  Deliver",
                BASIL,
                [
                    "Click green (ready) pizzas:",
                    "several clicks = one trip.",
                    "Send with B, M or C.",
                ],
            ),
            (
                "3  Keep it warm",
                CHEESE,
                [
                    "Warm: full price + tip.",
                    "Lukewarm: half price.",
                    "Cold: no money.",
                ],
            ),
        ]
        width, gap = 360, 30
        left = centre - (3 * width + 2 * gap) // 2
        for i, (title, colour, lines) in enumerate(steps):
            rect = pygame.Rect(left + i * (width + gap), 172, width, 160)
            self.card(rect)
            pygame.draw.rect(self.surface, colour, (rect.x, rect.y, 8, rect.height))
            self.text(title, rect.x + 26, rect.y + 18, colour, 32, True)
            for j, line in enumerate(lines):
                self.text(line, rect.x + 26, rect.y + 64 + j * 28, INK, 23)
        self.text("Choose a level", centre, 352, INK, 28, True, center=True)
        for i, level in enumerate(LEVELS.values()):
            box = pygame.Rect(left + i * (width + gap), 386, width, 70)
            chosen = level.name == game.level.name
            colour = LEVEL_COLOUR[level.name]
            pygame.draw.rect(self.surface, CARD, box, border_radius=12)
            frame = 4 if chosen else 2
            pygame.draw.rect(
                self.surface, colour if chosen else BORDER, box, frame, border_radius=12
            )
            title = f"{LEVEL_KEY[level.name]}  {level.name}"
            self.text(title, box.x + 20, box.y + 12, colour, 28, True)
            if chosen:
                self.pill("selected", box.right - 100, box.y + 14, colour)
            self.text(level.description, box.x + 20, box.y + 44, MUTED, 20)
            self.buttons.append((box, "level", level.name))
        notes = [
            "Watch out for traffic jams, rain, road works, a sick baker and rush hour.",
            "The green TIP frame recommends a baker and a vehicle. "
            "At the end you play against the computer.",
        ]
        for i, note in enumerate(notes):
            self.text(note, centre, 484 + i * 30, INK, 23, center=True)
        rect = pygame.Rect(centre - 190, 566, 380, 56)
        pygame.draw.rect(self.surface, TOMATO, rect, border_radius=28)
        self.text("Press SPACE to start", centre, 583, CARD, 30, True, center=True)
        self.buttons.append((rect, "start", ""))
        hint = "E / N / H choose a level   P pause   R restart   Esc quit"
        self.text(hint, centre, 646, MUTED, 20, center=True)

    # ---------- the city map ----------
    def draw_map(self, game: Game) -> None:
        events = active_events(game.shift.events, game.now)
        raining = any(event.kind == "rain" for event in events)
        area = pygame.Rect(MARGIN, MARGIN, MAP_SIZE, MAP_SIZE)
        ground = RAIN_GROUND if raining else GROUND
        pygame.draw.rect(self.surface, ground, area, border_radius=14)
        first, last = grid_to_pixel((-GRID, GRID)), grid_to_pixel((GRID, -GRID))
        for i in range(-GRID, GRID + 1):  # roads run through the block centres
            x, y = grid_to_pixel((i, -i))
            pygame.draw.line(self.surface, ROAD, (x, first[1]), (x, last[1]), 14)
            pygame.draw.line(self.surface, ROAD, (first[0], y), (last[0], y), 14)
        for gx in range(-GRID, GRID):  # houses and parks between the roads
            for gy in range(-GRID, GRID):
                x, y = grid_to_pixel((gx, gy + 1))
                colour = PARK if (gx * 7 + gy * 3) % 9 == 0 else HOUSE
                block = pygame.Rect(x + 11, y + 11, CELL - 22, CELL - 22)
                pygame.draw.rect(self.surface, colour, block, border_radius=6)
        if raining:
            for k in range(70):
                x = MARGIN + (k * 37) % MAP_SIZE
                y = MARGIN + (k * 53 + int(game.now * 60)) % MAP_SIZE
                pygame.draw.line(self.surface, RAIN_DROP, (x, y), (x - 3, y + 9), 2)
        self.draw_shop(*grid_to_pixel(SHOP))
        for order_id in game.visible_orders():
            x, y = grid_to_pixel(game.shift.find_order(order_id).address)
            colour = STATUS_COLOUR[game.status(order_id)]
            chosen = order_id == game.bake_target or order_id in game.selected
            self.draw_pizza(x, y, colour, label=str(order_id), selected=chosen)
        for trip in game.trips:
            gx, gy = position_at(trip.points, game.now)
            x = MARGIN + (gx + GRID) * CELL + CELL / 2
            y = MARGIN + (GRID - gy) * CELL + CELL / 2
            self.draw_vehicle(trip.vehicle, int(x), int(y))

    def draw_shop(self, x: int, y: int) -> None:
        roof = [(x - 26, y - 6), (x, y - 26), (x + 26, y - 6)]
        pygame.draw.polygon(self.surface, (170, 45, 35), roof)
        pygame.draw.rect(self.surface, TOMATO, (x - 22, y - 6, 44, 28), border_radius=3)
        self.text("PIZZA", x, y + 3, CARD, 17, True, center=True)

    def draw_pizza(
        self,
        x: float,
        y: float,
        ring,
        label: str = "",
        selected: bool = False,
        size: float = 1.0,
    ) -> None:
        """A pizza with a coloured ring for its status and its order number."""
        if selected:
            pygame.draw.circle(self.surface, INK, (x, y), 22 * size, 3)
        pygame.draw.circle(self.surface, ring, (x, y), 18 * size)
        pygame.draw.circle(self.surface, CRUST, (x, y), 14 * size)
        pygame.draw.circle(self.surface, CHEESE_TOP, (x, y), 11 * size)
        for dx, dy in [(-4, -3), (4, -4), (0, 5), (5, 3)]:
            spot = (x + dx * size, y + dy * size)
            pygame.draw.circle(self.surface, PEPPERONI, spot, 2.4 * size)
        if label:
            badge = (x + 15 * size, y - 15 * size)
            pygame.draw.circle(self.surface, INK, badge, 10)
            self.text(label, badge[0], badge[1] - 7, CARD, 17, True, center=True)

    def draw_vehicle(self, name: str, x: int, y: int) -> None:
        """Small round sign with a bike, motorbike or car."""
        pygame.draw.circle(self.surface, CARD, (x, y), 15)
        pygame.draw.circle(self.surface, SKY, (x, y), 15, 3)
        if name == "Car":
            pygame.draw.rect(self.surface, SKY, (x - 9, y - 6, 18, 9), border_radius=3)
            pygame.draw.rect(self.surface, SKY, (x - 5, y - 9, 10, 5), border_radius=2)
            for dx in (-5, 5):
                pygame.draw.circle(self.surface, INK, (x + dx, y + 4), 3)
        else:
            for dx in (-6, 6):
                pygame.draw.circle(self.surface, INK, (x + dx, y + 4), 4, 2)
            if name == "Motorbike":
                pygame.draw.rect(
                    self.surface, SKY, (x - 5, y - 4, 10, 6), border_radius=2
                )
            else:
                points = [(x - 6, y + 4), (x, y - 3), (x + 6, y + 4)]
                pygame.draw.lines(self.surface, SKY, False, points, 2)
            pygame.draw.line(self.surface, INK, (x + 3, y - 6), (x + 6, y - 6), 2)

    def draw_events(self, game: Game) -> None:
        events = active_events(game.shift.events, game.now)
        y = MARGIN + MAP_SIZE + 10
        if not events:
            self.text("No events right now.", MARGIN + 4, y + 4, MUTED, 19)
        for i, event in enumerate(events[:3]):
            rect = pygame.Rect(MARGIN, y + i * 24, MAP_SIZE, 21)
            pygame.draw.rect(self.surface, EVENT_BOX, rect, border_radius=6)
            words = f"{event.description()}   (until minute {event.end:.0f})"
            self.text(words, MARGIN + 10, rect.y + 4, INK, 18)

    # ---------- the side panel ----------
    def draw_panel(self, game: Game) -> None:
        x, w = PANEL_X, PANEL_W
        tip_text, tip_baker, tip_vehicle = game.tip()
        self.draw_header(game, pygame.Rect(x, MARGIN, w, 92))
        self.draw_orders(game, pygame.Rect(x, 128, w, 268))
        self.draw_kitchen(game, pygame.Rect(x, 408, w, 92), tip_baker)
        self.draw_fleet(game, pygame.Rect(x, 512, w, 92), tip_vehicle)
        tip_box = pygame.Rect(x, 616, w, 40)
        pygame.draw.rect(self.surface, TIP_BOX, tip_box, border_radius=10)
        self.text(tip_text, x + 14, 627, INK, 22, True)
        self.text(game.message, x + 4, 666, SKY, 19)
        self.text("P pause   R restart   Esc quit", x + 4, 690, MUTED, 17)

    def draw_header(self, game: Game, rect: pygame.Rect) -> None:
        self.card(rect)
        paused = "   PAUSED" if game.paused else ""
        clock = f"Minute {game.now:.0f} / {END_MINUTE}{paused}"
        width = self.text(clock, rect.x + 16, rect.y + 14, INK, 30, True)
        level = game.level.name
        self.pill(level, rect.x + 30 + width, rect.y + 18, LEVEL_COLOUR[level])
        bar = pygame.Rect(rect.x + 16, rect.y + 52, 300, 12)
        pygame.draw.rect(self.surface, BORDER, bar, border_radius=6)
        done = bar.copy()
        done.width = int(bar.width * game.now / END_MINUTE)
        pygame.draw.rect(self.surface, TOMATO, done, border_radius=6)
        last = bar.x + int(bar.width * SHIFT_MINUTES / END_MINUTE)
        pygame.draw.line(
            self.surface, INK, (last, bar.y - 4), (last, bar.bottom + 4), 2
        )
        self.text("last orders", last - 30, bar.bottom + 5, MUTED, 15)
        profit = game.profit()
        colour = BASIL if profit >= 0 else TOMATO
        self.text(
            f"{profit:.2f} EUR", rect.right - 16 - 190, rect.y + 12, colour, 36, True
        )
        stars = game.shift.stars
        rating = f"{sum(stars) / len(stars):.1f} stars" if stars else "no ratings yet"
        delivered = len(game.delivered)
        summary = f"{delivered} delivered  ·  {rating}"
        self.text(summary, rect.right - 16 - 190, rect.y + 54, MUTED, 19)

    def draw_orders(self, game: Game, rect: pygame.Rect) -> None:
        self.card(rect, "Orders", "click to select")
        orders = game.visible_orders()
        if not orders:
            self.text(
                "No open orders - waiting for customers.",
                rect.x + 16,
                rect.y + 50,
                MUTED,
            )
        for i, order_id in enumerate(orders[:8]):
            self.draw_order_row(game, order_id, rect.x + 10, rect.y + 44 + i * 27)
        if len(orders) > 8:
            more = f"+ {len(orders) - 8} more (on the map)"
            self.text(more, rect.x + 16, rect.bottom - 22, MUTED, 17)

    def draw_order_row(self, game: Game, order_id: int, x: int, y: int) -> None:
        order = game.shift.find_order(order_id)
        status = game.status(order_id)
        row = pygame.Rect(x, y, PANEL_W - 20, 25)
        if order_id == game.bake_target or order_id in game.selected:
            pygame.draw.rect(self.surface, (240, 235, 226), row, border_radius=6)
            pygame.draw.rect(self.surface, INK, row, 2, border_radius=6)
        self.buttons.append((row, "order", str(order_id)))
        self.text(f"#{order_id}", x + 8, y + 5, INK, 20, True)
        self.pill(STATUS_LABEL[status], x + 50, y + 3, STATUS_COLOUR[status])
        self.text(order.kind, x + 160, y + 5, INK, 20)
        if status == "oven":
            ready_at = game.shift.ready[order_id].ready_at
            self.text(f"ready at minute {ready_at:.0f}", x + 270, y + 5, MUTED, 19)
        elif status == "ready":
            warmth = game.shift.ready[order_id].temperature(game.now)
            track = pygame.Rect(x + 270, y + 8, 180, 10)
            pygame.draw.rect(self.surface, BORDER, track, border_radius=5)
            fill = track.copy()
            fill.width = int(track.width * warmth / 100)
            colour = BASIL if warmth >= 60 else CHEESE if warmth > 0 else MUTED
            pygame.draw.rect(self.surface, colour, fill, border_radius=5)
            self.text(f"{warmth:.0f} % warm", x + 462, y + 5, INK, 19)
        elif status == "on way":
            arrives = game.arrives[order_id]
            self.text(f"arrives at minute {arrives:.0f}", x + 270, y + 5, MUTED, 19)

    def draw_kitchen(self, game: Game, rect: pygame.Rect, tip: str | None) -> None:
        self.card(rect, "Kitchen", "keys 1 · 2 · 3")
        available = game.shift.available_bakers(game.now)
        width = (rect.width - 32 - 20) // 3
        for i, baker in enumerate(game.shift.bakers):
            sick = baker not in available
            if sick:
                state = "sick"
            elif baker.busy_until <= game.now:
                state = "free"
            else:
                state = f"busy until {baker.busy_until:.0f}"
            title = f"{BAKER_KEY[baker.name]}  {baker.name}"
            subtitle = f"burns {baker.burn_risk:.0%} · {state}"
            box = pygame.Rect(rect.x + 16 + i * (width + 10), rect.y + 40, width, 46)
            self.button(
                box, title, subtitle, "baker", baker.name, baker.name == tip, sick
            )

    def draw_fleet(self, game: Game, rect: pygame.Rect, tip: str | None) -> None:
        self.card(rect, "Vehicles", "keys B · M · C")
        width = (rect.width - 32 - 20) // 3
        for i, vehicle in enumerate(game.shift.vehicles):
            box = pygame.Rect(rect.x + 16 + i * (width + 10), rect.y + 40, width, 46)
            self.draw_vehicle_button(game, vehicle, box, vehicle.name == tip)

    def draw_vehicle_button(
        self, game: Game, vehicle: Vehicle, box: pygame.Rect, tip: bool
    ) -> None:
        home = vehicle.busy_until <= game.now
        state = "home" if home else f"back at {vehicle.busy_until:.0f}"
        title = f"{VEHICLE_KEY[vehicle.name]}  {vehicle.name}"
        subtitle = (
            f"{vehicle.capacity} pizzas · {vehicle.cost_per_trip:.0f} EUR · {state}"
        )
        self.button(box, title, subtitle, "vehicle", vehicle.name, tip, not home)

    # ---------- results ----------
    def draw_results(self, game: Game) -> None:
        player = game.shift.result()
        computer = game.computer or player
        won = player["profit"] > computer["profit"]
        centre = WIDTH // 2
        title = f"Shift over!  ({game.level.name})"
        self.text(title, centre, 30, INK, 60, True, center=True)
        banner = pygame.Rect(centre - 300, 96, 600, 56)
        pygame.draw.rect(
            self.surface, BASIL if won else TOMATO, banner, border_radius=28
        )
        verdict = "You beat the computer!" if won else "The computer wins this time."
        self.text(verdict, centre, 110, CARD, 34, True, center=True)
        self.draw_comparison(player, computer, pygame.Rect(40, 180, 760, 440))
        self.draw_highscores(game, pygame.Rect(820, 180, 420, 440))
        footer = "R = same level again     SPACE = menu     Esc = quit"
        self.text(footer, centre, 650, MUTED, 24, center=True)

    def draw_comparison(
        self, player: dict[str, float], computer: dict[str, float], card: pygame.Rect
    ) -> None:
        rows = [
            ("Profit", "profit", "{:.2f} EUR", "higher is better"),
            ("Pizzas delivered", "delivered", "{:.0f}", "higher is better"),
            ("Customer rating", "rating", "{:.1f} stars", "higher is better"),
            ("CO2", "co2_kg", "{:.1f} kg", "lower is better"),
            ("Pizzas burnt", "burnt", "{:.0f}", "lower is better"),
        ]
        self.card(card, "You vs. computer")
        self.pill("You", card.right - 200, card.y + 16, TOMATO)
        self.pill("Computer", card.right - 130, card.y + 16, MUTED)
        for i, (label, key, form, hint) in enumerate(rows):
            y = card.y + 64 + i * 74
            self.text(label, card.x + 24, y + 4, INK, 25, True)
            self.text(hint, card.x + 24, y + 30, MUTED, 17)
            biggest = max(abs(player[key]), abs(computer[key]), 1)
            for j, (values, colour) in enumerate([(player, TOMATO), (computer, MUTED)]):
                value = values[key]
                bar_y = y + 4 + j * 24
                length = max(4, int(300 * abs(value) / biggest))
                bar = pygame.Rect(card.x + 250, bar_y, length, 18)
                pygame.draw.rect(self.surface, colour, bar, border_radius=9)
                words = form.format(value)
                self.text(words, bar.right + 10, bar_y + 1, INK, 20, True)

    def draw_highscores(self, game: Game, card: pygame.Rect) -> None:
        self.card(card, f"Top 5  ({game.level.name})")
        place = game.highscore_place
        if place is not None:
            self.pill(f"New highscore: place {place}!", card.x + 16, card.y + 48, BASIL)
        if not game.highscores:
            self.text("No scores yet.", card.x + 20, card.y + 90, MUTED)
        for i, score in enumerate(game.highscores):
            y = card.y + 84 + i * 68
            row = pygame.Rect(card.x + 12, y, card.width - 24, 60)
            if i + 1 == place:
                pygame.draw.rect(self.surface, TIP_BOX, row, border_radius=10)
            self.text(f"{i + 1}.", row.x + 10, y + 10, INK, 30, True)
            profit = f"{score['profit']:.2f} EUR"
            self.text(profit, row.x + 52, y + 8, INK, 26, True)
            details = (
                f"{score['rating']:.1f} stars · {score['delivered']} pizzas · "
                f"{score['co2_kg']:.1f} kg CO2"
            )
            self.text(details, row.x + 52, y + 34, MUTED, 17)
            self.text(score["date"], row.right - 120, y + 12, MUTED, 17)

    # ---------- clicks ----------
    def handle_click(self, game: Game, x: int, y: int, menu: bool = False) -> str:
        """Pass a click to the game. Returns "start", a level name or "".

        menu=True on the start screen: only the buttons count, not the map.
        """
        for rect, kind, value in self.buttons:
            if rect.collidepoint(x, y):
                if kind == "start":
                    return "start"
                if kind == "level":
                    return value
                if kind == "order":
                    game.click_order(int(value))
                elif kind == "baker":
                    game.bake(value)
                elif kind == "vehicle":
                    game.dispatch(value)
                return ""
        if menu:
            return ""
        position = pixel_to_grid(x, y)
        for order_id in game.visible_orders():
            if game.shift.find_order(order_id).address == position:
                game.click_order(order_id)
                return ""
        return ""
