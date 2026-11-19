"""Smoke tests for screen.py: every screen can be drawn and clicked.

Runs without a window (SDL dummy driver).
"""

import os

os.environ["SDL_VIDEODRIVER"] = "dummy"  # no window during tests

import pygame

from screen import HEIGHT, WIDTH, Screen
from ui import END_MINUTE, Game, grid_to_pixel


def make_screen() -> Screen:
    pygame.init()
    return Screen(pygame.display.set_mode((WIDTH, HEIGHT)))


def test_draw_every_screen():
    screen = make_screen()
    game = Game(seed=1)
    screen.draw(game, started=False)  # start screen
    for _ in range(0, END_MINUTE, 5):  # game screen during the whole shift
        game.advance(5)
        screen.draw(game, started=True)
    assert game.finished
    screen.draw(game, started=True)  # results screen


def test_click_order_on_map_and_baker_button():
    screen = make_screen()
    game = Game(seed=1)
    first = game.shift.orders[0]
    game.advance(first.placed_at)
    screen.draw(game, started=True)
    screen.handle_click(game, *grid_to_pixel(first.address))  # click the pizza
    assert game.bake_target == first.id
    baker_buttons = [rect for rect, kind, _ in screen.buttons if kind == "baker"]
    screen.handle_click(game, *baker_buttons[2].center)  # Careful baker
    assert game.status(first.id) in ("oven", "waiting")  # baked (or burnt)
    assert game.bake_target is None


def test_start_screen_buttons():
    screen = make_screen()
    game = Game(seed=1)
    screen.draw(game, started=False)
    levels = {value: rect for rect, kind, value in screen.buttons if kind == "level"}
    assert set(levels) == {"Easy", "Normal", "Hard"}
    assert screen.handle_click(game, *levels["Hard"].center, menu=True) == "Hard"
    start = next(rect for rect, kind, _ in screen.buttons if kind == "start")
    assert screen.handle_click(game, *start.center, menu=True) == "start"


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
