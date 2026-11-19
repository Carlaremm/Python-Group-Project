"""Tests for roads.py: routes and detours. Values counted by hand."""

import random
from itertools import pairwise

from roads import (
    GRID,
    leg_lengths,
    on_map,
    random_street,
    road,
    shortest_path,
    trip_path,
)


def test_straight_path_without_closures():
    # first across, then up: (0,0) -> (2,0) -> (2,1)
    assert shortest_path((0, 0), (2, 1)) == [(0, 0), (1, 0), (2, 0), (2, 1)]
    assert shortest_path((3, 3), (3, 3)) == [(3, 3)]  # already there


def test_other_corner_if_first_is_closed():
    closed = frozenset({road((1, 0), (2, 0))})
    # across first is closed -> up first: (0,0) -> (0,1) -> (2,1)
    path = shortest_path((0, 0), (2, 1), closed)
    assert path == [(0, 0), (0, 1), (1, 1), (2, 1)]


def test_detour_on_a_straight_street():
    closed = frozenset({road((1, 0), (2, 0))})
    path = shortest_path((0, 0), (3, 0), closed)
    assert len(path) - 1 == 5  # 3 blocks + 1 up + 1 down
    assert path[0] == (0, 0) and path[-1] == (3, 0)
    for a, b in pairwise(path):
        assert road(a, b) not in closed


def test_trip_path_and_leg_lengths():
    # shop -> (2,0) -> (2,3) -> shop: 2 + 3 + 5 blocks
    assert leg_lengths((0, 0), [(2, 0), (2, 3)]) == [2, 3, 5]
    path = trip_path((0, 0), [(2, 0), (2, 3)])
    assert path[0] == path[-1] == (0, 0)
    assert len(path) - 1 == 10


def test_random_street():
    rng = random.Random(1)
    for _ in range(100):
        roads = random_street(rng, 3)
        assert len(roads) == 3
        for piece in roads:
            a, b = tuple(piece)
            assert on_map(a) and on_map(b)
            assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1  # neighbours
    assert GRID == 5


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
