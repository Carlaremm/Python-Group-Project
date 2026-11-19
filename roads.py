"""Streets of the Pizza Rush city: routes and detours around closed roads.

The city is a grid from -5 to 5 in both directions. Every point is a
crossing, and a road is the piece of street between two neighbouring
crossings. Vehicles drive the shortest way; if a road is closed (road works,
accident) they take the shortest detour.
"""

import random
from collections import deque
from itertools import pairwise

GRID = 5  # the map goes from -5 to 5 in both directions

Position = tuple[int, int]
Road = frozenset[Position]  # the two crossings at the ends of a piece of street

NO_CLOSURES: frozenset[Road] = frozenset()


def road(a: Position, b: Position) -> Road:
    return frozenset((a, b))


def on_map(p: Position) -> bool:
    return -GRID <= p[0] <= GRID and -GRID <= p[1] <= GRID


def neighbours(p: Position) -> list[Position]:
    """Crossings next to p (right, left, up, down) that are on the map."""
    x, y = p
    around = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return [q for q in around if on_map(q)]


def straight_path(a: Position, b: Position, across_first: bool) -> list[Position]:
    """Path with at most one corner: first across, then up/down (or reversed)."""
    path = [a]
    x, y = a
    steps = ["x", "y"] if across_first else ["y", "x"]
    for axis in steps:
        while (x if axis == "x" else y) != (b[0] if axis == "x" else b[1]):
            if axis == "x":
                x += 1 if b[0] > x else -1
            else:
                y += 1 if b[1] > y else -1
            path.append((x, y))
    return path


def is_open(path: list[Position], closed: frozenset[Road]) -> bool:
    return all(road(p, q) not in closed for p, q in pairwise(path))


def shortest_path(
    a: Position, b: Position, closed: frozenset[Road] = NO_CLOSURES
) -> list[Position]:
    """Crossings from a to b on the shortest open way.

    Without closures the vehicle goes across first, then up or down. If that
    is closed it tries the other corner, and otherwise searches the shortest
    detour (breadth-first search).
    """
    for across_first in (True, False):
        path = straight_path(a, b, across_first)
        if is_open(path, closed):
            return path
    came_from: dict[Position, Position | None] = {a: None}
    queue = deque([a])
    while queue:
        p = queue.popleft()
        if p == b:
            break
        for q in neighbours(p):
            if q not in came_from and road(p, q) not in closed:
                came_from[q] = p
                queue.append(q)
    if b not in came_from:  # cut off completely: drive through anyway
        return straight_path(a, b, True)
    path: list[Position] = [b]
    while path[-1] != a:
        previous = came_from[path[-1]]
        assert previous is not None
        path.append(previous)
    return path[::-1]


def trip_path(
    start: Position, stops: list[Position], closed: frozenset[Road] = NO_CLOSURES
) -> list[Position]:
    """All crossings of a trip: start -> every stop in order -> back to start."""
    path = [start]
    for target in [*stops, start]:
        path += shortest_path(path[-1], target, closed)[1:]
    return path


def leg_lengths(
    start: Position, stops: list[Position], closed: frozenset[Road] = NO_CLOSURES
) -> list[int]:
    """Blocks of each part of a trip, the way back to start included."""
    lengths = []
    position = start
    for target in [*stops, start]:
        lengths.append(len(shortest_path(position, target, closed)) - 1)
        position = target
    return lengths


def random_street(rng: random.Random, blocks: int) -> tuple[Road, ...]:
    """A straight piece of street, `blocks` roads long, somewhere on the map."""
    line = rng.randint(-GRID, GRID)
    first = rng.randint(-GRID, GRID - blocks)
    horizontal = rng.random() < 0.5
    roads = []
    for i in range(first, first + blocks):
        a, b = ((i, line), (i + 1, line)) if horizontal else ((line, i), (line, i + 1))
        roads.append(road(a, b))
    return tuple(roads)
