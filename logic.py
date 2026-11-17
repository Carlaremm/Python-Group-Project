"""Game logic for Pizza Rush: pizzas, temperature and payment."""

from dataclasses import dataclass

COOL_DOWN_MINUTES = 20  # after 20 game minutes a pizza is cold

PIZZA_TYPES = {
    "Margherita": {"bake_minutes": 4, "price": 8},
    "Salami": {"bake_minutes": 6, "price": 10},
    "Calzone": {"bake_minutes": 8, "price": 13},
}


@dataclass
class Pizza:
    kind: str
    ready_at: float  # game minute when the pizza left the oven

    def temperature(self, now: float) -> float:
        """Warmth in percent: 100 when fresh, 0 after COOL_DOWN_MINUTES."""
        minutes_waiting = now - self.ready_at
        warmth = 100 - minutes_waiting / COOL_DOWN_MINUTES * 100
        return max(0, min(100, warmth))

    def payment(self, now: float) -> float:
        """Money received at delivery, depending on temperature."""
        price = PIZZA_TYPES[self.kind]["price"]
        temp = self.temperature(now)
        if temp >= 60:
            return price + 2  # warm: full price plus tip
        if temp > 0:
            return price / 2  # lukewarm: half price
        return 0  # cold: no money
