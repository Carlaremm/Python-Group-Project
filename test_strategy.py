"""Tests for strategy.py. Expected values are calculated by hand."""

from logic import Baker, Order, Shift
from strategy import pick_vehicle, play_computer


def make_test_shift(baker_count: int) -> Shift:
    """Hand-made orders and bakers who never burn anything."""
    shift = Shift(seed=1)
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
    # waited 1.5 min -> 92.5 % warm -> 10 + 2 tip = 12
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
    result = play_computer(Shift(seed=1))
    assert result["delivered"] + result["burnt"] >= 12  # every order handled


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
