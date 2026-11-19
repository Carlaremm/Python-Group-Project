"""Random events for Pizza Rush: traffic jam, rain, road works, sick baker,
rush hour.

Every event is a time window in the shift. logic.py asks this file which
events are active at a given game minute. A trip is affected by the events
that are active when it leaves the shop.
"""

import random
from dataclasses import dataclass

# how long each event lasts (game minutes)
DURATION = {
    "traffic jam": 12,
    "rain": 15,
    "road works": 10,
    "sick baker": 15,
    "rush hour": 12,
}

DESCRIPTION = {
    "traffic jam": "Traffic jam: car twice as slow, motorbike a bit slower",
    "rain": "Rain: bike and motorbike 50 % slower",
    "road works": "Road works: detours, all vehicles 25 % slower",
    "sick baker": "{target} is sick and cannot bake",
    "rush hour": "Rush hour: extra orders are coming in",
}

RAIN_SLOWDOWN = {"Bike": 1.5, "Motorbike": 1.5, "Car": 1.0}
ROAD_WORKS_SLOWDOWN = 1.25
RUSH_HOUR_ORDERS = 3  # extra orders during rush hour


@dataclass
class Event:
    kind: str
    start: float  # game minute
    end: float  # game minute
    target: str = ""  # name of the sick baker, empty for other events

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
    """One event of each kind at a random time, sorted by start.

    kinds: which events to use, None = all of them.
    """
    events = []
    for kind, duration in DURATION.items():
        if kinds is not None and kind not in kinds:
            continue
        start = rng.randint(5, shift_minutes - duration)
        target = rng.choice(baker_names) if kind == "sick baker" else ""
        events.append(
            Event(kind=kind, start=start, end=start + duration, target=target)
        )
    return sorted(events, key=lambda e: e.start)


def active_events(events: list[Event], now: float) -> list[Event]:
    return [e for e in events if e.is_active(now)]


def is_active(events: list[Event], kind: str, now: float) -> bool:
    return any(e.kind == kind for e in active_events(events, now))


def extra_slowdown(events: list[Event], vehicle_name: str, now: float) -> float:
    """Factor for travel time from rain and road works (1.0 = normal)."""
    factor = 1.0
    if is_active(events, "rain", now):
        factor *= RAIN_SLOWDOWN[vehicle_name]
    if is_active(events, "road works", now):
        factor *= ROAD_WORKS_SLOWDOWN
    return factor


def sick_bakers(events: list[Event], now: float) -> list[str]:
    return [e.target for e in active_events(events, now) if e.kind == "sick baker"]


def rush_hour_times(rng: random.Random, events: list[Event]) -> list[int]:
    """Order times for the extra rush hour orders, at least 3 minutes apart."""
    for event in events:
        if event.kind == "rush hour":
            step = int((event.end - event.start) // RUSH_HOUR_ORDERS)  # 12 // 3 = 4
            return [
                int(event.start) + i * step + rng.randint(0, step - 3)
                for i in range(RUSH_HOUR_ORDERS)
            ]
    return []
