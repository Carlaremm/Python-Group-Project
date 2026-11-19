"""Tests for events.py and how events change the game. Values by hand."""

import random
from itertools import pairwise

from events import Event, extra_slowdown, make_events
from logic import Baker, Order, Shift


def make_test_shift(events: list[Event]) -> Shift:
    """One Salami order at (2, 0), a baker who never burns, chosen events."""
    shift = Shift(seed=1, with_events=False)
    shift.bakers = [Baker(name="Test", speed=1.0, burn_risk=0)]
    shift.orders = [Order(id=0, kind="Salami", address=(2, 0), placed_at=0)]
    shift.events = events
    return shift


def test_make_events():
    events = make_events(random.Random(1), 60, ["Fast", "Normal", "Careful"])
    kinds = {event.kind for event in events}
    assert kinds == {"traffic jam", "rain", "road works", "sick baker", "rush hour"}
    for event in events:
        assert 5 <= event.start and event.end <= 60  # inside the shift
    sick = next(event for event in events if event.kind == "sick baker")
    assert sick.target in ["Fast", "Normal", "Careful"]
    again = make_events(random.Random(1), 60, ["Fast", "Normal", "Careful"])
    assert events == again  # same seed, same events


def test_is_active():
    rain = Event(kind="rain", start=10, end=25)
    assert not rain.is_active(9.9)
    assert rain.is_active(10)  # starts at 10
    assert rain.is_active(24.9)
    assert not rain.is_active(25)  # over at 25


def test_extra_slowdown():
    rain = Event(kind="rain", start=0, end=10)
    works = Event(kind="road works", start=0, end=10)
    assert extra_slowdown([], "Bike", 5) == 1.0  # no events
    assert extra_slowdown([rain], "Bike", 5) == 1.5
    assert extra_slowdown([rain], "Car", 5) == 1.0  # car has a roof
    assert extra_slowdown([rain, works], "Bike", 5) == 1.5 * 1.25
    assert extra_slowdown([rain], "Bike", 20) == 1.0  # rain is over


def test_traffic_jam_slows_the_car():
    shift = make_test_shift([Event(kind="traffic jam", start=0, end=12)])
    shift.bake(0, "Test", now=0)  # Salami ready at 6
    payments = shift.dispatch("Car", [0], now=6)
    # car 1 min per block, jam doubles it: 2 blocks * 2 = 4 -> arrives at 10
    car = shift.find_vehicle("Car")
    assert car.busy_until == 14  # back: 10 + 2 blocks * 2
    assert payments == [12]  # waited 4 of 30 minutes -> 87 % warm


def test_rain_slows_the_bike():
    shift = make_test_shift([Event(kind="rain", start=0, end=15)])
    shift.bake(0, "Test", now=0)
    arrivals = shift.preview_arrivals("Bike", [(2, 0)], now=6)
    assert arrivals == [10.5]  # 2 blocks * 1.5 min * 1.5 rain = 4.5
    assert shift.find_vehicle("Bike").busy_until == 0  # preview does not drive


def test_sick_baker():
    shift = make_test_shift([Event(kind="sick baker", start=0, end=15, target="Test")])
    assert shift.available_bakers(5) == []
    try:
        shift.bake(0, "Test", now=5)
        raise AssertionError("should have raised an error")
    except ValueError:
        pass
    assert shift.bake(0, "Test", now=15)  # healthy again at minute 15


def test_rush_hour_orders():
    for seed in range(1, 21):
        shift = Shift(seed=seed)
        rush = next(e for e in shift.events if e.kind == "rush hour")
        extra = [o for o in shift.orders if o.id >= 8]  # ids 8, 9, 10
        assert len(extra) == 3
        times = sorted(o.placed_at for o in extra)
        assert all(rush.start <= t < rush.end for t in times)
        assert all(b - a >= 3 for a, b in pairwise(times))
        assert len({o.id for o in shift.orders}) == 11  # every id only once


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
