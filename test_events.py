"""Tests for events.py and how events change the game. Values by hand."""

import random
from itertools import pairwise

from events import Event, closed_roads, extra_slowdown, make_events
from logic import Baker, Order, Shift
from roads import road


def make_test_shift(events: list[Event]) -> Shift:
    """One Salami order at (2, 0), a baker who never burns, chosen events."""
    shift = Shift(seed=1, with_events=False)
    shift.bakers = [Baker(name="Test", speed=1.0, burn_risk=0)]
    shift.orders = [Order(id=0, kind="Salami", address=(2, 0), placed_at=0)]
    shift.events = events
    return shift


def test_make_events():
    events = make_events(random.Random(1), 60, ["Fast", "Normal", "Careful"])
    kinds = [event.kind for event in events]
    assert sorted(kinds) == sorted(
        ["traffic jam", "rain", "road works", "accident", "sick baker", "rush hour"]
    )  # one of each
    for event in events:
        assert 5 <= event.start and event.end <= 60  # inside the shift
    sick = next(event for event in events if event.kind == "sick baker")
    assert sick.target in ["Fast", "Normal", "Careful"]
    again = make_events(random.Random(1), 60, ["Fast", "Normal", "Careful"])
    assert events == again  # same seed, same events
    closures = [e for e in events if e.kind in ("road works", "accident")]
    assert all(len(e.roads) in (2, 3) for e in closures)  # closed street pieces


def test_kinds_can_repeat():
    kinds = ["accident", "accident", "rain"]
    events = make_events(random.Random(1), 60, ["Fast"], kinds)
    assert sorted(e.kind for e in events) == ["accident", "accident", "rain"]


def test_is_active():
    rain = Event(kind="rain", start=10, end=25)
    assert not rain.is_active(9.9)
    assert rain.is_active(10)  # starts at 10
    assert rain.is_active(24.9)
    assert not rain.is_active(25)  # over at 25


def test_extra_slowdown():
    rain = Event(kind="rain", start=0, end=10)
    assert extra_slowdown([], "Bike", 5) == 1.0  # no events
    assert extra_slowdown([rain], "Bike", 5) == 1.5
    assert extra_slowdown([rain], "Car", 5) == 1.0  # car has a roof
    assert extra_slowdown([rain], "Bike", 20) == 1.0  # rain is over


def test_closed_roads():
    blocked = road((1, 0), (2, 0))
    accident = Event(kind="accident", start=0, end=10, roads=(blocked,))
    assert closed_roads([accident], 5) == {blocked}
    assert closed_roads([accident], 10) == set()  # open again


def test_detour_around_accident():
    blocked = road((1, 0), (2, 0))
    shift = make_test_shift([Event(kind="accident", start=0, end=15, roads=(blocked,))])
    shift.bake(0, "Test", now=0)  # Salami ready at 6, customer at (2, 0)
    payments = shift.dispatch("Bike", [0], now=6)
    # straight way (0,0)-(1,0)-(2,0) is closed -> detour over y = 1: 4 blocks
    # bike 1 min per block: 4 * 1 = 4 -> arrives at 10, back at 14
    assert shift.find_vehicle("Bike").busy_until == 14
    assert payments == [12]  # waited 4 of 30 minutes -> 87 % warm
    car_co2 = shift.find_vehicle("Car").co2([(2, 0)], shift.closed_roads(6))
    assert car_co2 == 8 * 150  # 4 blocks there + 4 back


def test_traffic_jam_slows_the_car():
    shift = make_test_shift([Event(kind="traffic jam", start=0, end=12)])
    shift.bake(0, "Test", now=0)  # Salami ready at 6
    payments = shift.dispatch("Car", [0], now=6)
    # car 0.75 min per block, jam doubles it: 2 blocks * 1.5 = 3 -> arrives at 9
    car = shift.find_vehicle("Car")
    assert car.busy_until == 12  # back: 9 + 2 blocks * 1.5
    assert payments == [12]  # waited 3 of 30 minutes -> 90 % warm


def test_rain_slows_the_bike():
    shift = make_test_shift([Event(kind="rain", start=0, end=15)])
    shift.bake(0, "Test", now=0)
    arrivals = shift.preview_arrivals("Bike", [(2, 0)], now=6)
    assert arrivals == [9]  # 2 blocks * 1 min * 1.5 rain = 3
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
