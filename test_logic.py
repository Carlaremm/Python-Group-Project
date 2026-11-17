"""Tests for logic.py. Expected values are calculated by hand."""

from logic import Pizza


def test_temperature():
    pizza = Pizza(kind="Salami", ready_at=0)
    assert pizza.temperature(0) == 100  # fresh from the oven
    assert pizza.temperature(10) == 50  # 10 of 20 minutes gone
    assert pizza.temperature(20) == 0  # cold after 20 minutes
    assert pizza.temperature(30) == 0  # never below 0


def test_payment():
    pizza = Pizza(kind="Salami", ready_at=0)  # price 10 EUR
    assert pizza.payment(0) == 12  # warm: 10 + 2 tip
    assert pizza.payment(8) == 12  # 60 % warm: still full price
    assert pizza.payment(10) == 5  # lukewarm: 10 / 2
    assert pizza.payment(20) == 0  # cold: nothing


def test_ready_later():
    pizza = Pizza(kind="Margherita", ready_at=30)  # baked at minute 30
    assert pizza.temperature(35) == 75  # 5 minutes waiting


if __name__ == "__main__":
    test_temperature()
    test_payment()
    test_ready_later()
    print("All tests passed")
