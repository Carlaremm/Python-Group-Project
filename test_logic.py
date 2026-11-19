"""Tests for logic.py. Expected values are calculated by hand."""

import random
from itertools import pairwise

from logic import Baker, Order, Pizza, Shift, Vehicle, distance, route_blocks


def test_temperature():
    pizza = Pizza(kind="Salami", ready_at=0)
    assert pizza.temperature(0) == 100  # fresh from the oven
    assert pizza.temperature(15) == 50  # 15 of 30 minutes gone
    assert pizza.temperature(30) == 0  # cold after 30 minutes
    assert pizza.temperature(40) == 0  # never below 0


def test_payment():
    pizza = Pizza(kind="Salami", ready_at=0)  # price 10 EUR
    assert pizza.payment(0) == 12  # warm: 10 + 2 tip
    assert pizza.payment(12) == 12  # 60 % warm: still full price
    assert pizza.payment(15) == 5  # lukewarm: 10 / 2
    assert pizza.payment(30) == 0  # cold: nothing


def test_shorter_cool_down():
    pizza = Pizza(kind="Salami", ready_at=0, cool_down=20)  # Hard level
    assert pizza.temperature(10) == 50  # 10 of 20 minutes gone
    assert pizza.payment(10) == 5  # lukewarm: 10 / 2


def test_ready_later():
    pizza = Pizza(kind="Margherita", ready_at=30)  # baked at minute 30
    assert pizza.temperature(36) == 80  # 6 of 30 minutes waiting


def test_bake_time():
    rng = random.Random(1)
    fast = Baker(name="Fast", speed=0.75, burn_risk=0)
    pizza = fast.bake("Salami", now=0, rng=rng)
    assert pizza is not None  # burn_risk 0: can never burn
    assert pizza.ready_at == 4.5  # 6 minutes * 0.75


def test_oven_busy():
    rng = random.Random(1)
    baker = Baker(name="Normal", speed=1.0, burn_risk=0)
    first = baker.bake("Margherita", now=0, rng=rng)  # 0 -> 4
    second = baker.bake("Salami", now=1, rng=rng)  # waits until 4, then 4 -> 10
    assert first is not None and second is not None  # burn_risk 0: can never burn
    assert first.ready_at == 4
    assert second.ready_at == 10


def test_burn_risk():
    rng = random.Random(1)
    never = Baker(name="Never", speed=1.0, burn_risk=0)
    always = Baker(name="Always", speed=1.0, burn_risk=1)
    for _ in range(100):
        assert never.bake("Salami", now=0, rng=rng) is not None
        assert always.bake("Salami", now=0, rng=rng) is None


def test_distance():
    assert distance((0, 0), (3, 4)) == 7  # 3 across + 4 up
    assert distance((2, 5), (2, 5)) == 0  # same place


def test_route_blocks():
    # shop (0,0) -> (2,0) -> (2,3) -> back to (0,0): 2 + 3 + 5 = 10
    assert route_blocks([(2, 0), (2, 3)]) == 10


def test_deliver():
    bike = Vehicle(
        name="Bike",
        minutes_per_block=3,
        capacity=2,
        cost_per_trip=1,
        co2_per_block=0,
        jam_factor=0,
    )
    arrivals = bike.deliver([(2, 0), (2, 3)], now=10)
    assert arrivals == [16, 25]  # 10 + 2*3 = 16, then 16 + 3*3 = 25
    assert bike.busy_until == 40  # back home: 25 + 5*3 = 40


def test_deliver_jam():
    car = Vehicle(
        name="Car",
        minutes_per_block=2,
        capacity=6,
        cost_per_trip=5,
        co2_per_block=150,
        jam_factor=1,
    )
    assert car.deliver([(3, 0)], now=0, jam=True) == [12]  # 3 blocks * 2 min * 2


def test_capacity():
    bike = Vehicle(
        name="Bike",
        minutes_per_block=3,
        capacity=2,
        cost_per_trip=1,
        co2_per_block=0,
        jam_factor=0,
    )
    try:
        bike.deliver([(1, 0), (2, 0), (3, 0)], now=0)  # 3 pizzas on a bike
        raise AssertionError("should have raised an error")
    except ValueError:
        pass  # correct: too many pizzas


def test_co2():
    car = Vehicle(
        name="Car",
        minutes_per_block=2,
        capacity=6,
        cost_per_trip=5,
        co2_per_block=150,
        jam_factor=1,
    )
    assert car.co2([(2, 0), (2, 3)]) == 1500  # 10 blocks * 150 g


def make_test_shift() -> Shift:
    """A shift with hand-made orders, no events and a baker who never burns."""
    shift = Shift(seed=1, with_events=False)
    shift.bakers = [Baker(name="Test", speed=1.0, burn_risk=0)]
    shift.orders = [
        Order(id=0, kind="Salami", address=(2, 0), placed_at=0),
        Order(id=1, kind="Margherita", address=(2, 3), placed_at=0),
    ]
    return shift


def test_shift_one_delivery():
    shift = make_test_shift()
    assert shift.bake(0, "Test", now=0)  # Salami ready at minute 6
    payments = shift.dispatch("Bike", [0], now=6)  # arrives at 6 + 2*1 = 8
    assert payments == [12]  # waited 2 min -> 93 % warm -> 10 + 2 tip
    result = shift.result()
    assert result["delivered"] == 1
    assert result["profit"] == 8  # 12 revenue - 3 ingredients - 1 bike trip
    assert result["rating"] == 5
    assert result["co2_kg"] == 0  # bike


def test_shift_two_stops():
    shift = make_test_shift()
    shift.bake(0, "Test", now=0)  # Salami 0 -> 6
    shift.bake(1, "Test", now=0)  # Margherita waits for the oven: 6 -> 10
    payments = shift.dispatch("Car", [0, 1], now=10)
    # car 0.75 min per block
    # Salami arrives 10 + 2*0.75 = 11.5, waited 5.5 min -> 82 % -> 10 + 2 = 12
    # Margherita arrives 11.5 + 3*0.75 = 13.75, waited 3.75 -> 88 % -> 8 + 2 = 10
    assert payments == [12, 10]
    result = shift.result()
    assert result["profit"] == 22 - 6 - 5  # revenue - 2 ingredients - car trip
    assert result["rating"] == 5  # both warm
    assert result["co2_kg"] == 1.5  # 10 blocks * 150 g


def test_shift_burnt_pizza():
    shift = make_test_shift()
    shift.bakers = [Baker(name="Clumsy", speed=1.0, burn_risk=1)]
    assert not shift.bake(0, "Clumsy", now=0)
    assert shift.result()["burnt"] == 1
    assert shift.result()["profit"] == -3  # ingredients are lost
    try:
        shift.dispatch("Bike", [0], now=6)  # nothing to deliver
        raise AssertionError("should have raised an error")
    except ValueError:
        pass


def test_shift_rules():
    shift = make_test_shift()
    shift.orders[0].placed_at = 5
    try:
        shift.bake(0, "Test", now=0)  # customer has not ordered yet
        raise AssertionError("should have raised an error")
    except ValueError:
        pass
    shift.bake(0, "Test", now=5)  # ready at 11
    try:
        shift.dispatch("Bike", [0], now=8)  # still in the oven
        raise AssertionError("should have raised an error")
    except ValueError:
        pass


def test_orders_spread_out():
    for seed in range(1, 21):
        orders = Shift(seed=seed, with_events=False).orders  # no rush hour
        times = [order.placed_at for order in orders]
        assert len(times) == 8
        assert all(b - a >= 3 for a, b in pairwise(times))  # no pile-up


def test_every_customer_has_own_crossing():
    for seed in range(1, 21):
        addresses = [order.address for order in Shift(seed=seed).orders]
        assert len(addresses) == len(set(addresses))  # no pizzas on top of each other


def test_customers_close_by():
    for seed in range(1, 21):
        shift = Shift(seed=seed, max_distance=5)
        for order in shift.orders:
            assert 1 <= distance(order.address, (0, 0)) <= 5


def test_same_seed_same_orders():
    assert Shift(seed=7).orders == Shift(seed=7).orders
    assert Shift(seed=7).orders != Shift(seed=8).orders
    for order in Shift(seed=7).orders:
        assert order.address != (0, 0)  # never at the pizzeria


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
