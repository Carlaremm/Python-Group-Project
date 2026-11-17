"""Computer strategy: the benchmark the player tries to beat.

Rule: bake every order as soon as it comes in (with the baker who is free
first), then send each pizza alone with the fastest vehicle that is free.
No batching, no planning ahead.
"""

from logic import Shift, Vehicle

MAX_ATTEMPTS = 5  # give up on an order after 5 burnt pizzas


def pick_vehicle(vehicles: list[Vehicle], now: float) -> Vehicle:
    """Fastest vehicle that is back at the shop, else the one back first."""
    free = [v for v in vehicles if v.busy_until <= now]
    if free:
        return min(free, key=lambda v: v.minutes_per_block)
    return min(vehicles, key=lambda v: v.busy_until)


def play_computer(shift: Shift) -> dict[str, float]:
    """Play a whole shift with the computer strategy and return the score."""
    for order in sorted(shift.orders, key=lambda o: o.placed_at):
        now = order.placed_at
        for _ in range(MAX_ATTEMPTS):
            baker = min(shift.bakers, key=lambda b: b.busy_until)
            if shift.bake(order.id, baker.name, now):
                break  # pizza is ready, no need to bake again
        if order.id not in shift.ready:
            continue  # burnt too often, customer gets nothing
        ready_at = shift.ready[order.id].ready_at
        vehicle = pick_vehicle(shift.vehicles, ready_at)
        shift.dispatch(vehicle.name, [order.id], now=ready_at)
    return shift.result()


if __name__ == "__main__":
    print("Computer strategy, seed 1:", play_computer(Shift(seed=1)))
