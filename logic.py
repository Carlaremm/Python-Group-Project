"""Game logic for Pizza Rush: pizzas, temperature, payment and bakers."""

import random
from dataclasses import dataclass

COOL_DOWN_MINUTES = 20  # after 20 game minutes a pizza is cold

PIZZA_TYPES = {
    "Margherita": {"bake_minutes": 4, "price": 8},
    "Salami": {"bake_minutes": 6, "price": 10},
    "Calzone": {"bake_minutes": 8, "price": 13},
}


@dataclass
class Pizza:
    kind: str
    ready_at: float  # game minute when the pizza left the oven

    def temperature(self, now: float) -> float:
        """Warmth in percent: 100 when fresh, 0 after COOL_DOWN_MINUTES."""
        minutes_waiting = now - self.ready_at
        warmth = 100 - minutes_waiting / COOL_DOWN_MINUTES * 100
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

    def bake(self, kind: str, now: float, rng: random.Random) -> Pizza | None:
        """Bake one pizza. Returns the pizza, or None if it burnt."""
        start = max(now, self.busy_until)  # wait if the oven is still busy
        bake_time = PIZZA_TYPES[kind]["bake_minutes"] * self.speed
        self.busy_until = start + bake_time
        if rng.random() < self.burn_risk:
            return None  # burnt: oven time is lost, pizza must be baked again
        return Pizza(kind=kind, ready_at=self.busy_until)


def make_bakers() -> list[Baker]:
    """The three bakers from the game plan."""
    return [
        Baker(name="Fast", speed=0.75, burn_risk=0.20),
        Baker(name="Normal", speed=1.0, burn_risk=0.10),
        Baker(name="Careful", speed=1.25, burn_risk=0.02),
    ]

SHOP = (0, 0)  # position of the pizzeria on the grid map

Position = tuple[int, int]


def distance(a: Position, b: Position) -> int:
    """Blocks between two grid points (no diagonals, like city streets)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def route_blocks(stops: list[Position]) -> int:
    """Blocks for a full trip: shop -> all stops in order -> back to shop."""
    path = [SHOP] + stops + [SHOP]
    return sum(distance(path[i], path[i + 1]) for i in range(len(path) - 1))


@dataclass
class Vehicle:
    name: str
    minutes_per_block: float  # lower = faster
    capacity: int  # pizzas per trip
    cost_per_trip: float  # EUR
    co2_per_block: float  # grams
    jam_factor: float  # extra time in a traffic jam: 0 = none, 1 = twice as long
    busy_until: float = 0  # game minute when the vehicle is back at the shop

    def deliver(self, stops: list[Position], now: float, jam: bool = False) -> list[float]:
        """Drive the stops in order. Returns the arrival minute at each stop."""
        if len(stops) > self.capacity:
            raise ValueError(f"{self.name} can only carry {self.capacity} pizzas")
        speed = self.minutes_per_block * ((1 + self.jam_factor) if jam else 1)
        time = max(now, self.busy_until)  # wait if the vehicle is still out
        arrivals = []
        position = SHOP
        for stop in stops:
            time += distance(position, stop) * speed
            arrivals.append(time)
            position = stop
        self.busy_until = time + distance(position, SHOP) * speed  # drive back
        return arrivals

    def co2(self, stops: list[Position]) -> float:
        """Grams of CO2 for a full trip."""
        return route_blocks(stops) * self.co2_per_block


def make_vehicles() -> list[Vehicle]:
    """The three vehicles from the game plan."""
    return [
        Vehicle(name="Bike", minutes_per_block=3, capacity=2, cost_per_trip=1, co2_per_block=0, jam_factor=0),
        Vehicle(name="Motorbike", minutes_per_block=1.5, capacity=3, cost_per_trip=3, co2_per_block=50, jam_factor=0.2),
        Vehicle(name="Car", minutes_per_block=2, capacity=6, cost_per_trip=5, co2_per_block=150, jam_factor=1),
    ]
