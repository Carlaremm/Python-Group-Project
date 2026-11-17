"""Example: how to use the game logic from logic.py (for the UI team).

Run with: uv run example_shift.py
"""

from logic import Shift

shift = Shift(seed=1)  # same seed = same orders every time

# 1. Look at the orders of this shift
for order in shift.orders[:3]:
    print(
        f"Order {order.id}: {order.kind} to {order.address} at minute {order.placed_at}"
    )

# 2. Bake the first two orders (the "Careful" baker rarely burns pizzas)
first, second = shift.orders[0], shift.orders[1]
now = second.placed_at  # wait until both customers have ordered
for order in (first, second):
    ok = shift.bake(order.id, "Careful", now=now)
    print(f"Baking order {order.id}: {'ready' if ok else 'BURNT'}")

# 3. Send the car as soon as both pizzas are out of the oven
ready_ids = list(shift.ready)  # ids of pizzas waiting at the shop
oven_done = max(shift.ready[i].ready_at for i in ready_ids)
payments = shift.dispatch("Car", ready_ids, now=oven_done)
print(f"Car left at minute {oven_done}, payments: {payments}")

# 4. Score at the end
print(shift.result())
