"""Pygame user interface for Pizza Rush.

The UI only shows the game and passes the player's clicks to logic.py.
All rules, times and money are handled by the Shift class in logic.py.
"""

from dataclasses import dataclass
from itertools import pairwise

import pygame

from events import active_events
from logic import SHOP, Position, Shift, Vehicle
from strategy import play_computer, recommend_baker, recommend_vehicle

# ---------- settings ----------
SECONDS_PER_GAME_MINUTE = 2.0  # 2 real seconds = 1 game minute
SHIFT_MINUTES = 60  # orders come in during the first 60 minutes
END_MINUTE = 80  # the shift ends here, so late orders can still be delivered
GRID = 5  # the map goes from -5 to 5 in both directions
CELL = 52  # pixels per block
MARGIN = 24
MAP_SIZE = (2 * GRID + 1) * CELL
PANEL_X = MARGIN * 2 + MAP_SIZE
WIDTH, HEIGHT = 1200, MAP_SIZE + 2 * MARGIN + 60

BAKER_KEYS = {pygame.K_1: "Fast", pygame.K_2: "Normal", pygame.K_3: "Careful"}
VEHICLE_KEYS = {pygame.K_b: "Bike", pygame.K_m: "Motorbike", pygame.K_c: "Car"}
VEHICLE_LETTER = {"Bike": "B", "Motorbike": "M", "Car": "C"}

# colours (red, green, blue)
BACKGROUND = (250, 247, 240)
STREET = (225, 220, 210)
TEXT = (40, 40, 40)
GREY = (150, 150, 150)
RED = (210, 60, 50)
ORANGE = (235, 150, 40)
GREEN = (60, 160, 90)
BLUE = (60, 110, 200)
SHOP_COLOUR = (180, 40, 40)
SELECTED = (30, 30, 30)
TIP_BOX = (225, 242, 228)
EVENT_BOX = (253, 235, 210)
RAIN_TINT = (225, 235, 248)


# ---------- helpers without pygame (tested in test_ui.py) ----------
def grid_to_pixel(pos: Position) -> tuple[int, int]:
    """Centre of a grid block on the screen. y goes up on the map."""
    x = MARGIN + (pos[0] + GRID) * CELL + CELL // 2
    y = MARGIN + (GRID - pos[1]) * CELL + CELL // 2
    return x, y


def pixel_to_grid(x: int, y: int) -> Position | None:
    """Grid block under a screen point, or None outside the map."""
    column = (x - MARGIN) // CELL
    row = (y - MARGIN) // CELL
    if not (0 <= column <= 2 * GRID and 0 <= row <= 2 * GRID):
        return None
    return column - GRID, GRID - row


Waypoint = tuple[tuple[float, float], float]  # (grid position, game minute)


def route_waypoints(
    stops: list[Position], start: float, minutes_per_block: float
) -> list[Waypoint]:
    """Corners of a trip along the streets: first across, then up or down."""
    points: list[Waypoint] = [(SHOP, start)]
    position, time = SHOP, start
    for target in [*stops, SHOP]:
        corner = (target[0], position[1])
        for point in (corner, target):
            blocks = abs(point[0] - position[0]) + abs(point[1] - position[1])
            time += blocks * minutes_per_block
            points.append((point, time))
            position = point
    return points


def arrival_times(points: list[Waypoint], stop_count: int) -> list[float]:
    """Minute the vehicle reaches each stop (every stop follows one corner)."""
    return [points[2 + 2 * k][1] for k in range(stop_count)]


def position_at(points: list[Waypoint], now: float) -> tuple[float, float]:
    """Where a vehicle is at a given minute (in grid coordinates)."""
    if now <= points[0][1]:
        return points[0][0]
    for (a, t_a), (b, t_b) in pairwise(points):
        if now <= t_b:
            share = 0 if t_b == t_a else (now - t_a) / (t_b - t_a)
            return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share
    return points[-1][0]


@dataclass
class Trip:
    vehicle: str
    points: list[Waypoint]


# ---------- the game ----------
class Game:
    """Game state for the screen: current minute, selection and messages."""

    def __init__(self, seed: int = 1):
        self.seed = seed
        self.shift = Shift(seed=seed)
        self.now = 0.0
        self.paused = False
        self.bake_target: int | None = None  # order chosen for baking
        self.selected: list[int] = []  # ready pizzas chosen for a trip, in order
        self.delivered: dict[int, float] = {}  # order id -> payment
        self.arrives: dict[int, float] = {}  # order id -> minute of delivery
        self.trips: list[Trip] = []
        self.message = "Click an order, then press 1, 2 or 3 to bake it."
        self.computer: dict[str, float] | None = None

    # ----- state of one order -----
    def status(self, order_id: int) -> str:
        order = self.shift.find_order(order_id)
        if order_id in self.delivered:
            return "on way" if self.now < self.arrives[order_id] else "delivered"
        if order.placed_at > self.now:
            return "hidden"
        if order_id in self.shift.ready:
            if self.shift.ready[order_id].ready_at > self.now:
                return "oven"
            return "ready"
        return "waiting"

    def visible_orders(self) -> list[int]:
        return [
            o.id
            for o in self.shift.orders
            if self.status(o.id) not in ("hidden", "delivered")
        ]

    @property
    def finished(self) -> bool:
        return self.now >= END_MINUTE

    # ----- player actions -----
    def click_order(self, order_id: int) -> None:
        status = self.status(order_id)
        if status == "waiting":
            self.bake_target = order_id
            self.message = f"Order {order_id} selected. Press 1, 2 or 3 to bake."
        elif status == "ready":
            if order_id in self.selected:
                self.selected.remove(order_id)
            else:
                self.selected.append(order_id)
            self.message = f"Trip: {self.selected}. Press B, M or C to send."
        elif status == "oven":
            self.message = f"Order {order_id} is still in the oven."

    def bake(self, baker_name: str) -> None:
        if self.bake_target is None:
            self.message = "First click an order that is waiting (red)."
            return
        order_id = self.bake_target
        self.bake_target = None
        try:
            ok = self.shift.bake(order_id, baker_name, self.now)
        except ValueError as error:
            self.message = str(error)
            return
        if ok:
            ready_at = self.shift.ready[order_id].ready_at
            self.message = (
                f"{baker_name} bakes order {order_id}, ready at {ready_at:.0f}."
            )
        else:
            self.message = f"Burnt! {baker_name} burnt order {order_id}. Bake it again."

    def dispatch(self, vehicle_name: str) -> None:
        if not self.selected:
            self.message = "First click ready pizzas (green) for the trip."
            return
        vehicle = self.shift.find_vehicle(vehicle_name)
        if vehicle.busy_until > self.now:
            back = vehicle.busy_until
            self.message = f"{vehicle_name} is on a tour, back at minute {back:.0f}."
            return
        stops = [self.shift.find_order(i).address for i in self.selected]
        try:
            payments = self.shift.dispatch(vehicle_name, self.selected, self.now)
        except ValueError as error:
            self.message = str(error)
            return
        jam, slowdown = self.shift.road_conditions(vehicle_name, self.now)
        minutes = vehicle.travel_minutes(jam, slowdown)
        points = route_waypoints(stops, self.now, minutes)
        self.trips.append(Trip(vehicle=vehicle_name, points=points))
        arrivals = arrival_times(points, len(stops))
        for order_id, payment, arrival in zip(
            self.selected, payments, arrivals, strict=True
        ):
            self.delivered[order_id] = payment
            self.arrives[order_id] = arrival
        self.message = f"{vehicle_name} left with {len(self.selected)} pizza(s)."
        self.selected = []

    def advance(self, minutes: float) -> None:
        if self.paused or self.finished:
            return
        self.now = min(END_MINUTE, self.now + minutes)
        self.trips = [t for t in self.trips if t.points[-1][1] > self.now]
        if self.finished and self.computer is None:
            self.computer = play_computer(Shift(seed=self.seed))

    def tip(self) -> tuple[str, str | None, str | None]:
        """Advice for the player: text, recommended baker, recommended vehicle."""
        if self.bake_target is not None:
            kind = self.shift.find_order(self.bake_target).kind
            bakers = self.shift.available_bakers(self.now)
            baker = recommend_baker(bakers, kind, self.now)
            return f"Tip: bake #{self.bake_target} with {baker.name}.", baker.name, None
        if self.selected:
            vehicle, reason = recommend_vehicle(self.shift, self.selected, self.now)
            if vehicle is None:
                return f"Tip: {reason}", None, None
            return f"Tip: send with {vehicle.name} - {reason}.", None, vehicle.name
        statuses = {
            order_id: self.status(order_id) for order_id in self.visible_orders()
        }
        ready = [i for i, s in statuses.items() if s == "ready"]
        waiting = [i for i, s in statuses.items() if s == "waiting"]
        if ready:
            return (
                f"Next: click ready pizza #{ready[0]} (green) for a trip.",
                None,
                None,
            )
        if waiting:
            return f"Next: click order #{waiting[0]} (red) to bake it.", None, None
        in_oven = [i for i, s in statuses.items() if s == "oven"]
        if in_oven:
            ready_at = self.shift.ready[in_oven[0]].ready_at
            return (
                f"Wait: pizza #{in_oven[0]} is ready at minute {ready_at:.0f}.",
                None,
                None,
            )
        return "Waiting for new orders ...", None, None

    def profit(self) -> float:
        return self.shift.revenue - self.shift.costs


# ---------- drawing ----------
class Screen:
    """Draws a Game on a pygame surface and remembers clickable areas."""

    def __init__(self, surface: pygame.Surface):
        self.surface = surface
        self.font = pygame.font.SysFont(None, 22)
        self.small = pygame.font.SysFont(None, 18)
        self.big = pygame.font.SysFont(None, 36)
        self.buttons: list[tuple[pygame.Rect, str, str]] = []  # rect, kind, value

    def text(self, words: str, x: int, y: int, colour=TEXT, font=None) -> None:
        image = (font or self.font).render(words, True, colour)
        self.surface.blit(image, (x, y))

    def button(
        self, label: str, x: int, y: int, kind: str, value: str, tip: bool = False
    ) -> None:
        rect = pygame.Rect(x, y, 170, 30)
        pygame.draw.rect(self.surface, (255, 255, 255), rect, border_radius=6)
        if tip:  # recommended: thick green frame
            pygame.draw.rect(self.surface, GREEN, rect, 3, border_radius=6)
        else:
            pygame.draw.rect(self.surface, GREY, rect, 1, border_radius=6)
        self.text(label, x + 8, y + 8, font=self.small)
        self.buttons.append((rect, kind, value))

    def draw(self, game: Game) -> None:
        self.buttons = []
        self.surface.fill(BACKGROUND)
        if game.finished:
            self.draw_results(game)
        else:
            self.draw_map(game)
            self.draw_panel(game)
        pygame.display.flip()

    def draw_map(self, game: Game) -> None:
        events = active_events(game.shift.events, game.now)
        if any(event.kind == "rain" for event in events):
            pygame.draw.rect(
                self.surface, RAIN_TINT, (MARGIN, MARGIN, MAP_SIZE, MAP_SIZE)
            )
        for i, event in enumerate(events[:3]):
            y = MARGIN + MAP_SIZE + 4 + i * 20
            box = pygame.Rect(MARGIN, y, MAP_SIZE, 18)
            pygame.draw.rect(self.surface, EVENT_BOX, box, border_radius=4)
            words = f"{event.description()} (until minute {event.end:.0f})"
            self.text(words, MARGIN + 6, y + 2, TEXT, self.small)
        for i in range(-GRID, GRID + 1):  # streets run through the block centres
            x, _ = grid_to_pixel((i, 0))
            _, y = grid_to_pixel((0, i))
            top, bottom = MARGIN + CELL // 2, MARGIN + MAP_SIZE - CELL // 2
            pygame.draw.line(self.surface, STREET, (x, top), (x, bottom), 6)
            pygame.draw.line(self.surface, STREET, (top, y), (bottom, y), 6)
        shop_x, shop_y = grid_to_pixel(SHOP)
        pygame.draw.rect(self.surface, SHOP_COLOUR, (shop_x - 16, shop_y - 16, 32, 32))
        self.text("P", shop_x - 5, shop_y - 8, (255, 255, 255))
        colours = {"waiting": RED, "oven": ORANGE, "ready": GREEN, "on way": GREY}
        for order_id in game.visible_orders():
            order = game.shift.find_order(order_id)
            x, y = grid_to_pixel(order.address)
            pygame.draw.circle(self.surface, colours[game.status(order_id)], (x, y), 13)
            self.text(str(order_id), x - 6, y - 7, (255, 255, 255), self.small)
            if order_id == game.bake_target or order_id in game.selected:
                pygame.draw.circle(self.surface, SELECTED, (x, y), 17, 3)
        for trip in game.trips:
            gx, gy = position_at(trip.points, game.now)
            x = MARGIN + (gx + GRID) * CELL + CELL / 2
            y = MARGIN + (GRID - gy) * CELL + CELL / 2
            pygame.draw.circle(self.surface, BLUE, (int(x), int(y)), 11)
            letter = VEHICLE_LETTER[trip.vehicle]
            self.text(letter, int(x) - 5, int(y) - 7, (255, 255, 255), self.small)

    def draw_panel(self, game: Game) -> None:
        x = PANEL_X
        state = "PAUSED" if game.paused else ""
        self.text(
            f"Minute {game.now:4.1f} / {END_MINUTE}   {state}", x, 24, font=self.big
        )
        self.text(f"Profit: {game.profit():.2f} EUR", x, 62)
        self.text(f"Delivered: {len(game.delivered)}", x + 220, 62)

        self.text("Orders (click to select)", x, 96)
        row_y = 120
        for order_id in game.visible_orders()[:10]:
            self.draw_order_row(game, order_id, x, row_y)
            row_y += 24

        tip_text, tip_baker, tip_vehicle = game.tip()
        self.text("Bakers (keys 1-3)", x, 372)
        available = game.shift.available_bakers(game.now)
        for i, baker in enumerate(game.shift.bakers):
            free = "free" if baker.busy_until <= game.now else f"{baker.busy_until:.0f}"
            if baker not in available:
                free = "sick"
            label = f"{i + 1} {baker.name} ({free})"
            tip = baker.name == tip_baker
            self.button(label, x + i * 180, 396, "baker", baker.name, tip)

        self.text("Vehicles (keys B, M, C)", x, 440)
        for i, vehicle in enumerate(game.shift.vehicles):
            tip = vehicle.name == tip_vehicle
            self.draw_vehicle_button(game, vehicle, x + i * 180, 464, tip)

        self.text(game.message, x, 508, BLUE)
        pygame.draw.rect(self.surface, TIP_BOX, (x, 532, 550, 30), border_radius=6)
        self.text(tip_text, x + 10, 540, TEXT)
        legend = "red = waiting   orange = in oven   green = ready   grey = on the way"
        self.text(legend, x, 576, GREY, self.small)
        self.text("P pause   R restart   Esc quit", x, 598, GREY, self.small)

    def draw_order_row(self, game: Game, order_id: int, x: int, y: int) -> None:
        order = game.shift.find_order(order_id)
        status = game.status(order_id)
        rect = pygame.Rect(x, y - 2, 540, 22)
        if order_id == game.bake_target or order_id in game.selected:
            pygame.draw.rect(self.surface, (230, 230, 230), rect)
        self.text(f"#{order_id}", x + 4, y, font=self.small)
        self.text(order.kind, x + 40, y, font=self.small)
        self.text(status, x + 140, y, font=self.small)
        self.buttons.append((rect, "order", str(order_id)))
        if status == "oven":
            ready_at = game.shift.ready[order_id].ready_at
            self.text(f"ready at {ready_at:.0f}", x + 230, y, GREY, self.small)
        elif status == "ready":
            warmth = game.shift.ready[order_id].temperature(game.now)
            bar = pygame.Rect(x + 230, y + 3, int(warmth * 1.5), 12)
            colour = GREEN if warmth >= 60 else ORANGE if warmth > 0 else GREY
            pygame.draw.rect(self.surface, colour, bar)
            self.text(f"{warmth:.0f} % warm", x + 390, y, font=self.small)

    def draw_vehicle_button(
        self, game: Game, vehicle: Vehicle, x: int, y: int, tip: bool
    ) -> None:
        home = vehicle.busy_until <= game.now
        state = "home" if home else f"back {vehicle.busy_until:.0f}"
        label = f"{VEHICLE_LETTER[vehicle.name]} {vehicle.name} ({state})"
        self.button(label, x, y, "vehicle", vehicle.name, tip)

    def draw_results(self, game: Game) -> None:
        player = game.shift.result()
        computer = game.computer or {}
        self.text("Shift over!", 80, 60, font=self.big)
        rows = [
            ("Pizzas delivered", "delivered", "{:.0f}"),
            ("Pizzas burnt", "burnt", "{:.0f}"),
            ("Profit (EUR)", "profit", "{:.2f}"),
            ("Rating (stars)", "rating", "{:.1f}"),
            ("CO2 (kg)", "co2_kg", "{:.1f}"),
        ]
        self.text("You", 380, 120)
        self.text("Computer", 520, 120)
        for i, (label, key, form) in enumerate(rows):
            y = 160 + i * 36
            self.text(label, 80, y)
            self.text(form.format(player[key]), 380, y)
            self.text(form.format(computer.get(key, 0)), 520, y)
        won = player["profit"] > computer.get("profit", 0)
        verdict = "You beat the computer!" if won else "The computer wins this time."
        self.text(verdict, 80, 360, GREEN if won else RED, self.big)
        self.text("Press R to play again or Esc to quit.", 80, 410, GREY)

    def handle_click(self, game: Game, x: int, y: int) -> None:
        for rect, kind, value in self.buttons:
            if rect.collidepoint(x, y):
                if kind == "order":
                    game.click_order(int(value))
                elif kind == "baker":
                    game.bake(value)
                elif kind == "vehicle":
                    game.dispatch(value)
                return
        position = pixel_to_grid(x, y)
        for order_id in game.visible_orders():
            if game.shift.find_order(order_id).address == position:
                game.click_order(order_id)
                return


def run(seed: int = 1) -> None:
    """Open the window and play one shift."""
    pygame.init()
    pygame.display.set_caption("Pizza Rush")
    screen = Screen(pygame.display.set_mode((WIDTH, HEIGHT)))
    clock = pygame.time.Clock()
    game = Game(seed=seed)
    running = True
    while running:
        seconds = clock.tick(30) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and not game.finished:
                screen.handle_click(game, *event.pos)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game = Game(seed=seed)
                elif event.key == pygame.K_p:
                    game.paused = not game.paused
                elif event.key in BAKER_KEYS and not game.finished:
                    game.bake(BAKER_KEYS[event.key])
                elif event.key in VEHICLE_KEYS and not game.finished:
                    game.dispatch(VEHICLE_KEYS[event.key])
        game.advance(seconds / SECONDS_PER_GAME_MINUTE)
        screen.draw(game)
    pygame.quit()
