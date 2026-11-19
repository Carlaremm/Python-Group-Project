"""Random events for Pizza Rush: traffic jam, rain, road works, accident,
sick baker, rush hour.

Every event is a time window in the shift. logic.py asks this file which
events are active at a given game minute. A trip is affected by the events
that are active when it leaves the shop.
"""

import random
from dataclasses import dataclass

from roads import Road, random_street

# how long each event lasts (game minutes)
DURATION = {
    "traffic jam": 12,
    "rain": 15,
    "road works": 15,
    "accident": 10,
    "sick baker": 15,
    "rush hour": 12,
}

DESCRIPTION = {
    "traffic jam": "Traffic jam: car twice as slow, motorbike a bit slower",
    "rain": "Rain: bike and motorbike 50 % slower",
    "road works": "Road works: street closed, vehicles drive around it",
    "accident": "Accident: street closed, vehicles drive around it",
    "sick baker": "{target} is sick and cannot bake",
    "rush hour": "Rush hour: extra orders are coming in",
}

RAIN_SLOWDOWN = {"Bike": 1.5, "Motorbike": 1.5, "Car": 1.0}
CLOSED_BLOCKS = {"road works": 3, "accident": 2}  # length of the closed street


@dataclass
class Event:
    kind: str
    start: float  # game minute
    end: float  # game minute
    target: str = ""  # name of the sick baker, empty for other events
    roads: tuple[Road, ...] = ()  # closed roads (road works, accident)

    def is_active(self, now: float) -> bool:
        return self.start <= now < self.end

    def description(self) -> str:
        return DESCRIPTION[self.kind].format(target=self.target)


def make_events(
    rng: random.Random,
    shift_minutes: int,
    baker_names: list[str],
    kinds: list[str] | None = None,
) -> list[Event]:
    """Events at random times, sorted by start.

    kinds: which events to use, None = one of each. A kind can appear twice,
    e.g. two accidents on the Hard level.
    """
    events = []
    for kind in list(DURATION) if kinds is None else kinds:
        duration = DURATION[kind]
        start = rng.randint(5, shift_minutes - duration)
        target = rng.choice(baker_names) if kind == "sick baker" else ""
        roads = random_street(rng, CLOSED_BLOCKS[kind]) if kind in CLOSED_BLOCKS else ()
        events.append(Event(kind, start, start + duration, target, roads))
    return sorted(events, key=lambda e: e.start)


def active_events(events: list[Event], now: float) -> list[Event]:
    return [e for e in events if e.is_active(now)]


def is_active(events: list[Event], kind: str, now: float) -> bool:
    return any(e.kind == kind for e in active_events(events, now))


def extra_slowdown(events: list[Event], vehicle_name: str, now: float) -> float:
    """Factor for travel time from rain (1.0 = normal)."""
    if is_active(events, "rain", now):
        return RAIN_SLOWDOWN[vehicle_name]
    return 1.0


def closed_roads(events: list[Event], now: float) -> frozenset[Road]:
    """All roads closed right now by road works or accidents."""
    return frozenset(road for e in active_events(events, now) for road in e.roads)


def sick_bakers(events: list[Event], now: float) -> list[str]:
    return [e.target for e in active_events(events, now) if e.kind == "sick baker"]


def rush_hour_times(rng: random.Random, events: list[Event], count: int) -> list[int]:
    """Order times for `count` extra rush hour orders, evenly spread.

    With 3 orders in 12 minutes they are at least 3 minutes apart.
    """
    for event in events:
        if event.kind == "rush hour":
            step = int((event.end - event.start) // count)  # 12 // 3 = 4
            jitter = max(0, step - 3)
            return [
                int(event.start) + i * step + rng.randint(0, jitter)
                for i in range(count)
            ]
    return []
