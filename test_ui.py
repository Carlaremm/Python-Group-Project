"""Tests for the helper functions and game actions in ui.py (no window needed)."""

from logic import Baker, Order, Shift
from ui import (
    CELL,
    MARGIN,
    Game,
    arrival_times,
    grid_to_pixel,
    pixel_to_grid,
    position_at,
    route_waypoints,
)


def test_grid_to_pixel():
    centre = MARGIN + 5 * CELL + CELL // 2  # block 0 is the 6th block
    assert grid_to_pixel((0, 0)) == (centre, centre)
    assert grid_to_pixel((1, 0)) == (centre + CELL, centre)  # right
    assert grid_to_pixel((0, 1)) == (centre, centre - CELL)  # up = smaller y


def test_pixel_to_grid():
    for position in [(0, 0), (-5, 5), (3, -2)]:
        assert pixel_to_grid(*grid_to_pixel(position)) == position
    assert pixel_to_grid(0, 0) is None  # outside the map


def test_route_waypoints():
    # shop -> (2, 3): 2 blocks across, 3 up; motorbike 0.75 min per block
    points = route_waypoints([(2, 3)], start=10, minutes_per_block=0.75)
    assert points[1] == ((2, 0), 11.5)  # corner after 2 blocks
    assert points[2] == ((2, 3), 13.75)  # customer after 5 blocks
    assert points[-1] == ((0, 0), 17.5)  # back home after 10 blocks
    assert arrival_times(points, 1) == [13.75]


def test_position_at():
    points = route_waypoints([(2, 0)], start=0, minutes_per_block=1)
    assert position_at(points, 0) == (0, 0)
    assert position_at(points, 1) == (1, 0)  # halfway to the customer
    assert position_at(points, 99) == (0, 0)  # back home


def make_game() -> Game:
    game = Game(seed=1)
    game.shift = Shift(seed=1, with_events=False)
    game.shift.bakers = [Baker(name="Test", speed=1.0, burn_risk=0)]
    game.shift.orders = [Order(id=0, kind="Salami", address=(2, 0), placed_at=0)]
    return game


def test_play_one_order():
    game = make_game()
    assert game.status(0) == "waiting"
    game.click_order(0)
    game.bake("Test")  # ready at minute 6
    assert game.status(0) == "oven"
    game.advance(6)
    assert game.status(0) == "ready"
    game.click_order(0)
    game.dispatch("Bike")  # 2 blocks * 1.5 min -> arrives at minute 9
    assert game.status(0) == "on way"
    game.advance(3)
    assert game.status(0) == "delivered"
    assert game.delivered[0] == 12  # 3 minutes waiting -> 90 % warm


def test_vehicle_must_be_home():
    game = make_game()
    game.shift.orders.append(Order(id=1, kind="Salami", address=(1, 0), placed_at=0))
    for order_id in (0, 1):
        game.click_order(order_id)
        game.bake("Test")
    game.advance(12)  # both pizzas ready
    game.click_order(0)
    game.dispatch("Bike")  # bike away until 12 + 4 * 1.5 = 18
    game.click_order(1)
    game.dispatch("Bike")
    assert 1 not in game.delivered  # refused, bike is not back yet
    assert "on a tour" in game.message


def test_levels():
    easy = Game(seed=1, level="Easy")
    assert len(easy.shift.orders) == 6  # no rush hour on Easy
    assert {e.kind for e in easy.shift.events} == {"traffic jam", "rain"}
    hard = Game(seed=1, level="Hard")
    assert len(hard.shift.orders) == 10 + 3  # 10 orders + 3 rush hour orders
    assert hard.shift.cool_down == 20
    assert hard.computer is None  # the computer only plays at the end


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
