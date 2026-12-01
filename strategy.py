"""Computer strategy: the benchmark the player tries to beat.

Rule: bake every order as soon as it comes in (with the baker who is free
first), then send each pizza alone with the fastest vehicle that is free.
No batching, no planning ahead.
"""

from logic import PIZZA_TYPES, Baker, Shift, Vehicle

MAX_ATTEMPTS = 5  # give up on an order after 5 burnt pizzas


def pick_vehicle(vehicles: list[Vehicle], now: float) -> Vehicle:
    """Fastest vehicle that is back at the shop, else the one back first."""
    free = [v for v in vehicles if v.busy_until <= now]
    if free:
        return min(free, key=lambda v: v.minutes_per_block)
    return min(vehicles, key=lambda v: v.busy_until)


def recommend_baker(bakers: list[Baker], kind: str, now: float) -> Baker:
    """Baker whose pizza is expected to be ready first.

    Expected time = waiting for the oven + baking time, plus the chance of
    having to bake again (burn risk), so the fast but clumsy baker is not
    always the best choice.
    """

    def expected_ready(baker: Baker) -> float:
        bake_time = PIZZA_TYPES[kind]["bake_minutes"] * baker.speed
        return max(now, baker.busy_until) + bake_time * (1 + baker.burn_risk)

    return min(bakers, key=lambda b: (expected_ready(b), b.burn_risk))


def recommend_vehicle(
    shift: Shift, order_ids: list[int], now: float
) -> tuple[Vehicle | None, str]:
    """Cheapest vehicle at the shop that brings all pizzas warm (>= 60 %).

    If no vehicle can do that, the one with the warmest last pizza.
    Returns the vehicle (or None) and a short reason for the player.
    """
    stops = [shift.find_order(i).address for i in order_ids]
    pizzas = [shift.ready[i] for i in order_ids]
    options = []
    for vehicle in shift.vehicles:
        if vehicle.busy_until > now or vehicle.capacity < len(order_ids):
            continue
        arrivals = shift.preview_arrivals(vehicle.name, stops, now)  # test drive
        pairs = zip(pizzas, arrivals, strict=True)  # one arrival per pizza
        coldest = min(p.temperature(t) for p, t in pairs)
        options.append((vehicle, coldest))
    if not options:
        return None, f"No vehicle at the shop can take {len(order_ids)} pizza(s)."
    warm = [(v, c) for v, c in options if c >= 60]
    if warm:
        vehicle, _ = min(warm, key=lambda o: (o[0].cost_per_trip, o[0].co2_per_block))
        return vehicle, "cheapest one that keeps every pizza warm"
    vehicle, coldest = max(options, key=lambda o: o[1])
    return vehicle, f"warmest option, but a pizza arrives at {coldest:.0f} %"


def play_computer(shift: Shift) -> dict[str, float]:
    """Play a whole shift with the computer strategy and return the score."""
    for order in sorted(shift.orders, key=lambda o: o.placed_at):
        now = order.placed_at
        for _ in range(MAX_ATTEMPTS):
            baker = min(shift.available_bakers(now), key=lambda b: b.busy_until)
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
