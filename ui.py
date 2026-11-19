"""Game state for the Pizza Rush screen: what is selected, which trips are
on the road, tips for the player.

Drawing happens in screen.py, the game loop in main.py. All rules, times and
money are handled by the Shift class in logic.py.
"""

from dataclasses import dataclass
from itertools import pairwise

from highscores import Score
from logic import SHOP, Shift
from roads import GRID, NO_CLOSURES, Position, Road, trip_path
from strategy import play_computer, recommend_baker, recommend_vehicle

# ---------- settings ----------
SHIFT_MINUTES = 60  # orders come in during the first 60 minutes
END_MINUTE = 80  # the shift ends here, so late orders can still be delivered
CELL = 56  # pixels per block
MARGIN = 24  # pixels around the map
MAP_SIZE = (2 * GRID + 1) * CELL


ALL_EVENTS = (
    "traffic jam",
    "rain",
    "road works",
    "accident",
    "sick baker",
    "rush hour",
)


@dataclass(frozen=True)
class Level:
    """One difficulty level."""

    name: str
    seconds_per_minute: float  # real seconds per game minute (higher = slower)
    cool_down: float  # game minutes until a pizza is cold
    orders: int  # normal orders
    rush_orders: int  # extra orders during rush hour
    max_distance: int  # customers live at most this many blocks away
    events: tuple[str, ...]  # which events happen (a kind can appear twice)
    description: str  # shown on the start screen


LEVELS = {
    "Easy": Level(
        "Easy", 2.0, 40, 8, 3, 5, ALL_EVENTS, "8 + 3 orders, warm for 40 min, close by"
    ),
    "Normal": Level(
        "Normal", 1.5, 30, 10, 3, 6, ALL_EVENTS, "10 + 3 orders, warm for 30 min"
    ),
    "Hard": Level(
        "Hard",
        1.5,
        30,
        13,
        4,
        7,
        (*ALL_EVENTS, "accident", "traffic jam"),
        "13 + 4 orders, more accidents",
    ),
}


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
    stops: list[Position],
    start: float,
    minutes_per_block: float,
    closed: frozenset[Road] = NO_CLOSURES,
) -> list[Waypoint]:
    """Corners and stops of a trip with the minute the vehicle is there.

    The route is the one logic.py uses: shortest way, detours around closed
    roads. Straight pieces are merged, so only corners and stops remain.
    """
    path = trip_path(SHOP, stops, closed)
    points: list[Waypoint] = []
    for i, point in enumerate(path):
        first, last = i == 0, i == len(path) - 1
        turn = not (first or last) and (
            path[i - 1][0] != path[i + 1][0] and path[i - 1][1] != path[i + 1][1]
        )
        if first or last or turn or point in stops:
            points.append((point, start + i * minutes_per_block))
    return points


def arrival_times(points: list[Waypoint], stops: list[Position]) -> list[float]:
    """Minute the vehicle reaches each stop, in the order of the stops."""
    times: list[float] = []
    for point, time in points[1:]:
        while len(times) < len(stops) and point == stops[len(times)]:
            times.append(time)
    return times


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

    def __init__(self, seed: int = 1, level: str = "Normal"):
        self.seed = seed
        self.level = LEVELS[level]
        self.shift = self.make_shift()
        self.now = 0.0
        self.paused = False
        self.bake_target: int | None = None  # order chosen for baking
        self.selected: list[int] = []  # ready pizzas chosen for a trip, in order
        self.delivered: dict[int, float] = {}  # order id -> payment
        self.arrives: dict[int, float] = {}  # order id -> minute of delivery
        self.trips: list[Trip] = []
        self.message = "Click an order, then press 1, 2 or 3 to bake it."
        self.computer: dict[str, float] | None = None
        self.score_saved = False  # set by main.py after saving the highscore
        self.highscore_place: int | None = None  # 1-5, or None if not in top 5
        self.highscores: list[Score] = []  # top 5 of this level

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
        elif status == "on way":
            self.message = f"Order {order_id} is already on the way."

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
        closed = self.shift.closed_roads(self.now)
        points = route_waypoints(stops, self.now, minutes, closed)
        self.trips.append(Trip(vehicle=vehicle_name, points=points))
        arrivals = arrival_times(points, stops)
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
            self.computer = play_computer(self.make_shift())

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

    def make_shift(self) -> Shift:
        """A new shift for this seed and level (also used for the computer)."""
        return Shift(
            seed=self.seed,
            order_count=self.level.orders,
            cool_down=self.level.cool_down,
            event_kinds=list(self.level.events),
            rush_orders=self.level.rush_orders,
            max_distance=self.level.max_distance,
        )

    def profit(self) -> float:
        return self.shift.revenue - self.shift.costs
