"""Game logic for Pizza Rush: pizzas, temperature, payment and bakers."""

import random
from dataclasses import dataclass, replace

from events import (
    Event,
    closed_roads,
    extra_slowdown,
    is_active,
    make_events,
    rush_hour_times,
    sick_bakers,
)
from roads import NO_CLOSURES, Position, Road, leg_lengths

COOL_DOWN_MINUTES = 30  # after 30 game minutes a pizza is cold

PIZZA_TYPES = {
    "Margherita": {"bake_minutes": 4, "price": 8},
    "Salami": {"bake_minutes": 6, "price": 10},
    "Calzone": {"bake_minutes": 8, "price": 13},
}


@dataclass
class Pizza:
    kind: str
    ready_at: float  # game minute when the pizza left the oven
    cool_down: float = COOL_DOWN_MINUTES  # minutes until it is cold

    def temperature(self, now: float) -> float:
        """Warmth in percent: 100 when fresh, 0 after cool_down minutes."""
        minutes_waiting = now - self.ready_at
        warmth = 100 - minutes_waiting / self.cool_down * 100
        return max(0, min(100, warmth))

    def payment(self, now: float) -> float:
        """Money received at delivery, depending on temperature."""
        price = PIZZA_TYPES[self.kind]["price"]
        temp = self.temperature(now)
        if temp >= 60:
            return price + 2  # warm: full price plus tip
        if temp > 0:
            return price / 2  # lukewarm: half price
        return 0  # cold: no money


@dataclass
class Baker:
    name: str
    speed: float  # 1.0 = normal, 0.75 = needs only 75 % of the time
    burn_risk: float  # chance that a pizza burns, 0.1 = 10 %
    busy_until: float = 0  # game minute when the oven is free again

    def bake(
        self,
        kind: str,
        now: float,
        rng: random.Random,
        cool_down: float = COOL_DOWN_MINUTES,
    ) -> Pizza | None:
        """Bake one pizza. Returns the pizza, or None if it burnt."""
        start = max(now, self.busy_until)  # wait if the oven is still busy
        bake_time = PIZZA_TYPES[kind]["bake_minutes"] * self.speed
        self.busy_until = start + bake_time
        if rng.random() < self.burn_risk:
            return None  # burnt: oven time is lost, pizza must be baked again
        return Pizza(kind=kind, ready_at=self.busy_until, cool_down=cool_down)


def make_bakers() -> list[Baker]:
    """The three bakers from the game plan."""
    return [
        Baker(name="Fast", speed=0.75, burn_risk=0.20),
        Baker(name="Normal", speed=1.0, burn_risk=0.10),
        Baker(name="Careful", speed=1.25, burn_risk=0.02),
    ]


SHOP = (0, 0)  # position of the pizzeria on the grid map


def distance(a: Position, b: Position) -> int:
    """Blocks between two grid points (no diagonals, like city streets)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def route_blocks(stops: list[Position], closed: frozenset[Road] = NO_CLOSURES) -> int:
    """Blocks for a full trip: shop -> all stops in order -> back to shop.

    Closed roads make the trip longer (detour).
    """
    return sum(leg_lengths(SHOP, stops, closed))


@dataclass
class Vehicle:
    name: str
    minutes_per_block: float  # lower = faster
    capacity: int  # pizzas per trip
    cost_per_trip: float  # EUR
    co2_per_block: float  # grams
    jam_factor: float  # extra time in a traffic jam: 0 = none, 1 = twice as long
    busy_until: float = 0  # game minute when the vehicle is back at the shop

    def deliver(
        self,
        stops: list[Position],
        now: float,
        jam: bool = False,
        slowdown: float = 1.0,
        closed: frozenset[Road] = NO_CLOSURES,
    ) -> list[float]:
        """Drive the stops in order. Returns the arrival minute at each stop.

        jam: traffic jam (uses jam_factor), slowdown: extra factor, e.g. rain,
        closed: closed roads, the vehicle drives around them.
        """
        if len(stops) > self.capacity:
            raise ValueError(f"{self.name} can only carry {self.capacity} pizzas")
        speed = self.travel_minutes(jam, slowdown)
        time = max(now, self.busy_until)  # wait if the vehicle is still out
        *to_stops, way_back = leg_lengths(SHOP, stops, closed)
        arrivals = []
        for blocks in to_stops:
            time += blocks * speed
            arrivals.append(time)
        self.busy_until = time + way_back * speed  # drive back to the shop
        return arrivals

    def travel_minutes(self, jam: bool = False, slowdown: float = 1.0) -> float:
        """Minutes per block, including a traffic jam and other slowdowns."""
        jam_multiplier = (1 + self.jam_factor) if jam else 1
        return self.minutes_per_block * jam_multiplier * slowdown

    def co2(
        self, stops: list[Position], closed: frozenset[Road] = NO_CLOSURES
    ) -> float:
        """Grams of CO2 for a full trip (detours included)."""
        return route_blocks(stops, closed) * self.co2_per_block


def make_vehicles() -> list[Vehicle]:
    """The three vehicles from the game plan.

    Travel times were halved after balancing tests and made a third shorter
    again after our playtest (see README).
    """
    return [
        Vehicle(
            name="Bike",
            minutes_per_block=1.0,
            capacity=2,
            cost_per_trip=1,
            co2_per_block=0,
            jam_factor=0,
        ),
        Vehicle(
            name="Motorbike",
            minutes_per_block=0.5,
            capacity=3,
            cost_per_trip=3,
            co2_per_block=50,
            jam_factor=0.2,
        ),
        Vehicle(
            name="Car",
            minutes_per_block=0.75,
            capacity=6,
            cost_per_trip=5,
            co2_per_block=150,
            jam_factor=1,
        ),
    ]


INGREDIENT_COST = 3  # EUR per pizza baked, also when it burns


@dataclass
class Order:
    id: int
    kind: str
    address: Position
    placed_at: float  # game minute when the customer ordered


def random_address(
    rng: random.Random, max_distance: int = 10, taken: set[Position] | None = None
) -> Position:
    """A customer's crossing, at most max_distance blocks from the pizzeria.

    Crossings in `taken` (other customers of this shift) are avoided, so two
    pizzas never lie on top of each other on the map. If (almost) every
    crossing is taken, a used one is allowed again.
    """
    taken = taken or set()
    for attempt in range(200):
        address = (rng.randint(-5, 5), rng.randint(-5, 5))
        if address == SHOP or distance(address, SHOP) > max_distance:
            continue  # nobody orders from inside the pizzeria or too far away
        if address not in taken or attempt >= 100:
            return address
    raise ValueError("no crossing found")  # cannot happen on an 11 x 11 map


def make_orders(
    rng: random.Random, count: int, shift_minutes: int, max_distance: int = 10
) -> list[Order]:
    """Random orders spread evenly over the shift, sorted by time.

    Each order gets its own time slot, so orders never pile up: with 8 orders
    in 60 minutes there are at least about 4 minutes between two orders.
    """
    slot = shift_minutes / count
    orders = []
    for i in range(count):
        placed_at = round(i * slot + rng.uniform(0, slot / 2))
        taken = {order.address for order in orders}
        address = random_address(rng, max_distance, taken)
        kind = rng.choice(list(PIZZA_TYPES))
        orders.append(Order(id=i, kind=kind, address=address, placed_at=placed_at))
    return orders


def stars_for(temperature: float) -> int:
    """Customer rating from 1 to 5 stars."""
    if temperature >= 60:
        return 5
    if temperature > 0:
        return 3
    return 1


class Shift:
    """One game: all orders, bakers, vehicles and the money.

    order_count, cool_down, event_kinds, rush_orders and max_distance (how far
    away customers live, in blocks) set the difficulty
    (see LEVELS in ui.py). event_kinds=None means one event of each kind.
    """

    def __init__(
        self,
        seed: int = 1,
        order_count: int = 8,
        cool_down: float = COOL_DOWN_MINUTES,
        event_kinds: list[str] | None = None,
        rush_orders: int = 3,
        max_distance: int = 10,
        shift_minutes: int = 60,
        with_events: bool = True,
    ):
        self.rng = random.Random(seed)  # same seed = same shift every time
        self.cool_down = cool_down
        self.rush_orders = rush_orders
        self.max_distance = max_distance
        self.bakers = make_bakers()
        self.vehicles = make_vehicles()
        self.orders = make_orders(self.rng, order_count, shift_minutes, max_distance)
        self.events: list[Event] = []
        if with_events:
            names = [baker.name for baker in self.bakers]
            self.events = make_events(self.rng, shift_minutes, names, event_kinds)
            self.add_rush_hour_orders()
        self.ready: dict[int, Pizza] = {}  # order id -> pizza waiting at the shop
        self.revenue = 0.0
        self.costs = 0.0
        self.co2 = 0.0
        self.delivered = 0
        self.burnt = 0
        self.stars: list[int] = []

    def add_rush_hour_orders(self) -> None:
        """Extra orders during rush hour, with new ids after the normal ones."""
        for placed_at in rush_hour_times(self.rng, self.events, self.rush_orders):
            taken = {order.address for order in self.orders}
            address = random_address(self.rng, self.max_distance, taken)
            kind = self.rng.choice(list(PIZZA_TYPES))
            order_id = len(self.orders)
            self.orders.append(Order(order_id, kind, address, placed_at))
        self.orders.sort(key=lambda order: order.placed_at)

    def available_bakers(self, now: float) -> list[Baker]:
        """Bakers who are not sick right now."""
        sick = sick_bakers(self.events, now)
        return [baker for baker in self.bakers if baker.name not in sick]

    def preview_arrivals(
        self, vehicle_name: str, stops: list[Position], now: float
    ) -> list[float]:
        """Arrival times for a trip, without sending the vehicle (test drive)."""
        vehicle = replace(self.find_vehicle(vehicle_name))  # copy
        return self.drive(vehicle, stops, now)

    def drive(self, vehicle: Vehicle, stops: list[Position], now: float) -> list[float]:
        """Drive a trip with the events that are active when it leaves."""
        jam, slowdown = self.road_conditions(vehicle.name, now)
        closed = self.closed_roads(now)
        return vehicle.deliver(stops, now, jam=jam, slowdown=slowdown, closed=closed)

    def closed_roads(self, now: float) -> frozenset[Road]:
        """Roads closed right now by road works or accidents."""
        return closed_roads(self.events, now)

    def road_conditions(self, vehicle_name: str, now: float) -> tuple[bool, float]:
        """Traffic jam yes/no and extra slowdown for a vehicle right now."""
        jam = is_active(self.events, "traffic jam", now)
        return jam, extra_slowdown(self.events, vehicle_name, now)

    def find_order(self, order_id: int) -> Order:
        for order in self.orders:
            if order.id == order_id:
                return order
        raise ValueError(f"No order with id {order_id}")

    def find_baker(self, name: str) -> Baker:
        for baker in self.bakers:
            if baker.name == name:
                return baker
        raise ValueError(f"No baker called {name}")

    def find_vehicle(self, name: str) -> Vehicle:
        for vehicle in self.vehicles:
            if vehicle.name == name:
                return vehicle
        raise ValueError(f"No vehicle called {name}")

    def bake(self, order_id: int, baker_name: str, now: float) -> bool:
        """Bake the pizza for one order. Returns False if it burnt."""
        order = self.find_order(order_id)
        if now < order.placed_at:
            raise ValueError(f"Order {order_id} has not been placed yet")
        if baker_name in sick_bakers(self.events, now):
            raise ValueError(f"{baker_name} is sick right now")
        self.costs += INGREDIENT_COST
        baker = self.find_baker(baker_name)
        pizza = baker.bake(order.kind, now, self.rng, self.cool_down)
        if pizza is None:
            self.burnt += 1
            return False
        self.ready[order_id] = pizza
        return True

    def dispatch(
        self, vehicle_name: str, order_ids: list[int], now: float
    ) -> list[float]:
        """Send a vehicle with ready pizzas. Returns the payment for each pizza."""
        for order_id in order_ids:
            if order_id not in self.ready:
                raise ValueError(f"Pizza for order {order_id} is not ready")
            if self.ready[order_id].ready_at > now:
                raise ValueError(f"Pizza for order {order_id} is still in the oven")
        vehicle = self.find_vehicle(vehicle_name)
        stops = [self.find_order(order_id).address for order_id in order_ids]
        arrivals = self.drive(vehicle, stops, now)
        payments = []
        for order_id, arrival in zip(order_ids, arrivals, strict=True):
            pizza = self.ready.pop(order_id)
            payments.append(pizza.payment(arrival))
            self.stars.append(stars_for(pizza.temperature(arrival)))
        self.revenue += sum(payments)
        self.costs += vehicle.cost_per_trip
        self.co2 += vehicle.co2(stops, self.closed_roads(now))
        self.delivered += len(order_ids)
        return payments

    def result(self) -> dict[str, float]:
        """Score at the end of the shift."""
        rating = sum(self.stars) / len(self.stars) if self.stars else 0
        return {
            "delivered": self.delivered,
            "burnt": self.burnt,
            "profit": self.revenue - self.costs,
            "rating": round(rating, 1),
            "co2_kg": self.co2 / 1000,
        }
