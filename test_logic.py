"""Tests for logic.py. Expected values are calculated by hand."""

import random

from logic import Baker, Pizza, Vehicle, distance, route_blocks


def test_temperature():
    pizza = Pizza(kind="Salami", ready_at=0)
    assert pizza.temperature(0) == 100  # fresh from the oven
    assert pizza.temperature(10) == 50  # 10 of 20 minutes gone
    assert pizza.temperature(20) == 0  # cold after 20 minutes
    assert pizza.temperature(30) == 0  # never below 0


def test_payment():
    pizza = Pizza(kind="Salami", ready_at=0)  # price 10 EUR
    assert pizza.payment(0) == 12  # warm: 10 + 2 tip
    assert pizza.payment(8) == 12  # 60 % warm: still full price
    assert pizza.payment(10) == 5  # lukewarm: 10 / 2
    assert pizza.payment(20) == 0  # cold: nothing


def test_ready_later():
    pizza = Pizza(kind="Margherita", ready_at=30)  # baked at minute 30
    assert pizza.temperature(35) == 75  # 5 minutes waiting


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
    bike = Vehicle(name="Bike", minutes_per_block=3, capacity=2, cost_per_trip=1, co2_per_block=0, jam_factor=0)
    arrivals = bike.deliver([(2, 0), (2, 3)], now=10)
    assert arrivals == [16, 25]  # 10 + 2*3 = 16, then 16 + 3*3 = 25
    assert bike.busy_until == 40  # back home: 25 + 5*3 = 40


def test_deliver_jam():
    car = Vehicle(name="Car", minutes_per_block=2, capacity=6, cost_per_trip=5, co2_per_block=150, jam_factor=1)
    assert car.deliver([(3, 0)], now=0, jam=True) == [12]  # 3 blocks * 2 min * 2


def test_capacity():
    bike = Vehicle(name="Bike", minutes_per_block=3, capacity=2, cost_per_trip=1, co2_per_block=0, jam_factor=0)
    try:
        bike.deliver([(1, 0), (2, 0), (3, 0)], now=0)  # 3 pizzas on a bike
        assert False, "should have raised an error"
    except ValueError:
        pass  # correct: too many pizzas


def test_co2():
    car = Vehicle(name="Car", minutes_per_block=2, capacity=6, cost_per_trip=5, co2_per_block=150, jam_factor=1)
    assert car.co2([(2, 0), (2, 3)]) == 1500  # 10 blocks * 150 g


if __name__ == "__main__":
    test_temperature()
    test_payment()
    test_ready_later()
    test_bake_time()
    test_oven_busy()
    test_burn_risk()
    test_distance()
    test_route_blocks()
    test_deliver()
    test_deliver_jam()
    test_capacity()
    test_co2()
    print("All tests passed")
