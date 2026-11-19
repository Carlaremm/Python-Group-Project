"""Game logic for Pizza Rush: pizzas, temperature, payment and bakers."""

import random
from dataclasses import dataclass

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

    def deliver(
        self, stops: list[Position], now: float, jam: bool = False
    ) -> list[float]:
        """Drive the stops in order. Returns the arrival minute at each stop."""
        if len(stops) > self.capacity:
            raise ValueError(f"{self.name} can only carry {self.capacity} pizzas")
        speed = self.minutes_per_block * (1 + self.jam_factor if jam else 1)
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
    """The three vehicles from the game plan.

    Travel times were halved after balancing tests (see README).
    """
    return [
        Vehicle(
            name="Bike",
            minutes_per_block=1.5,
            capacity=2,
            cost_per_trip=1,
            co2_per_block=0,
            jam_factor=0,
        ),
        Vehicle(
            name="Motorbike",
            minutes_per_block=0.75,
            capacity=3,
            cost_per_trip=3,
            co2_per_block=50,
            jam_factor=0.2,
        ),
        Vehicle(
            name="Car",
            minutes_per_block=1,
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


def make_orders(rng: random.Random, count: int, shift_minutes: int) -> list[Order]:
    """Random orders spread evenly over the shift, sorted by time.

    Each order gets its own time slot, so orders never pile up: with 8 orders
    in 60 minutes there are at least about 4 minutes between two orders.
    """
    slot = shift_minutes / count
    orders = []
    for i in range(count):
        placed_at = round(i * slot + rng.uniform(0, slot / 2))
        address = SHOP
        while address == SHOP:  # nobody orders from inside the pizzeria
            address = (rng.randint(-5, 5), rng.randint(-5, 5))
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
    """One game: all orders, bakers, vehicles and the money."""

    def __init__(self, seed: int = 1, order_count: int = 8, shift_minutes: int = 60):
        self.rng = random.Random(seed)  # same seed = same shift every time
        self.bakers = make_bakers()
        self.vehicles = make_vehicles()
        self.orders = make_orders(self.rng, order_count, shift_minutes)
        self.ready: dict[int, Pizza] = {}  # order id -> pizza waiting at the shop
        self.revenue = 0.0
        self.costs = 0.0
        self.co2 = 0.0
        self.delivered = 0
        self.burnt = 0
        self.stars: list[int] = []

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
        self.costs += INGREDIENT_COST
        pizza = self.find_baker(baker_name).bake(order.kind, now, self.rng)
        if pizza is None:
            self.burnt += 1
            return False
        self.ready[order_id] = pizza
        return True

    def dispatch(
        self, vehicle_name: str, order_ids: list[int], now: float, jam: bool = False
    ) -> list[float]:
        """Send a vehicle with ready pizzas. Returns the payment for each pizza."""
        for order_id in order_ids:
            if order_id not in self.ready:
                raise ValueError(f"Pizza for order {order_id} is not ready")
            if self.ready[order_id].ready_at > now:
                raise ValueError(f"Pizza for order {order_id} is still in the oven")
        vehicle = self.find_vehicle(vehicle_name)
        stops = [self.find_order(order_id).address for order_id in order_ids]
        arrivals = vehicle.deliver(stops, now, jam)
        payments = []
        for order_id, arrival in zip(order_ids, arrivals):
            pizza = self.ready.pop(order_id)
            payments.append(pizza.payment(arrival))
            self.stars.append(stars_for(pizza.temperature(arrival)))
        self.revenue += sum(payments)
        self.costs += vehicle.cost_per_trip
        self.co2 += vehicle.co2(stops)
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
