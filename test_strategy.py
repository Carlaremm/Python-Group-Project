"""Tests for strategy.py. Expected values are calculated by hand."""

from logic import Baker, Order, Shift
from strategy import (
    pick_vehicle,
    play_computer,
    recommend_baker,
    recommend_vehicle,
)


def make_test_shift(baker_count: int) -> Shift:
    """Hand-made orders, no events and bakers who never burn anything."""
    shift = Shift(seed=1, with_events=False)
    shift.bakers = [
        Baker(name=f"Test{i}", speed=1.0, burn_risk=0) for i in range(baker_count)
    ]
    shift.orders = [
        Order(id=0, kind="Salami", address=(2, 0), placed_at=0),
        Order(id=1, kind="Salami", address=(1, 0), placed_at=0),
    ]
    return shift


def test_pick_vehicle():
    shift = Shift(seed=1)
    assert pick_vehicle(shift.vehicles, now=0).name == "Motorbike"  # fastest
    shift.find_vehicle("Motorbike").busy_until = 10
    assert pick_vehicle(shift.vehicles, now=5).name == "Car"  # next fastest
    for vehicle in shift.vehicles:
        vehicle.busy_until = 20
    shift.find_vehicle("Bike").busy_until = 15
    assert pick_vehicle(shift.vehicles, now=5).name == "Bike"  # back first


def test_one_order():
    shift = make_test_shift(baker_count=1)
    shift.orders = shift.orders[:1]
    result = play_computer(shift)
    # Salami 0 -> 6, motorbike: 2 blocks * 0.75 = 1.5 min -> arrives 7.5
    # waited 1.5 min -> 95 % warm -> 10 + 2 tip = 12
    assert result["delivered"] == 1
    assert result["profit"] == 12 - 3 - 3  # revenue - ingredients - motorbike
    assert result["co2_kg"] == 0.2  # 4 blocks * 50 g


def test_two_orders_two_vehicles():
    shift = make_test_shift(baker_count=2)
    result = play_computer(shift)
    # both bakers: Salami 0 -> 6
    # order 0: motorbike (fastest), arrives 6 + 2*0.75 = 7.5 -> 12 EUR
    # order 1: motorbike busy until 9 -> car, arrives 6 + 1*1 = 7 -> 12 EUR
    assert result["delivered"] == 2
    assert result["profit"] == 24 - 6 - 3 - 5
    assert result["co2_kg"] == 0.5  # motorbike 200 g + car 300 g


def test_full_shift_runs():
    shift = Shift(seed=1)  # with events: 8 normal + 3 rush hour orders
    result = play_computer(shift)
    assert result["delivered"] == len(shift.orders) == 11  # every order delivered


def test_recommend_baker():
    shift = Shift(seed=1)  # Fast 0.75 / 20 %, Normal 1.0 / 10 %, Careful 1.25 / 2 %
    # Salami (6 min), all free: Fast 6*0.75*1.2 = 5.4, Normal 6.6, Careful 7.65
    assert recommend_baker(shift.bakers, "Salami", now=0).name == "Fast"
    # Fast busy until 3: 3 + 5.4 = 8.4 -> Normal (6.6) is better
    shift.find_baker("Fast").busy_until = 3
    assert recommend_baker(shift.bakers, "Salami", now=0).name == "Normal"


def test_recommend_vehicle_warm_and_cheap():
    shift = make_test_shift(baker_count=1)
    shift.bake(0, "Test0", now=0)  # Salami ready at 6
    # bike: 2 blocks * 1.5 = 3 min -> 90 % warm, and it is the cheapest
    vehicle, reason = recommend_vehicle(shift, [0], now=6)
    assert vehicle is not None and vehicle.name == "Bike"
    assert "cheapest" in reason


def test_recommend_vehicle_capacity():
    shift = make_test_shift(baker_count=1)
    shift.orders.append(Order(id=2, kind="Salami", address=(0, 1), placed_at=0))
    for order_id in (0, 1, 2):
        shift.bake(order_id, "Test0", now=0)  # ready at 6, 12 and 18
    # 3 pizzas: the bike only carries 2. Pizza 0 has waited since minute 6:
    # motorbike reaches it at 18 + 2*0.75 = 19.5 -> 13.5 min -> 55 % (not warm)
    # car reaches it at 18 + 2*1 = 20 -> 14 min -> 53 % -> motorbike is warmer
    vehicle, reason = recommend_vehicle(shift, [0, 1, 2], now=18)
    assert vehicle is not None and vehicle.name == "Motorbike"
    assert "warmest" in reason


def test_recommend_vehicle_none_free():
    shift = make_test_shift(baker_count=1)
    shift.bake(0, "Test0", now=0)
    for vehicle in shift.vehicles:
        vehicle.busy_until = 50
    vehicle, reason = recommend_vehicle(shift, [0], now=6)
    assert vehicle is None and "No vehicle" in reason


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
