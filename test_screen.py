"""Smoke tests for screen.py: every screen can be drawn and clicked.

Runs without a window (SDL dummy driver).
"""

import os

os.environ["SDL_VIDEODRIVER"] = "dummy"  # no window during tests

import pygame

from screen import FONT_DIR, FONT_FILES, HEIGHT, SCALE, WIDTH, Screen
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


def make_ready_pizza_game() -> tuple[Screen, Game, int]:
    """A game at the moment the first pizza is ready, screen drawn."""
    screen = make_screen()
    game = Game(seed=1)
    game.shift.bakers[0].burn_risk = 0  # Fast baker never burns in this test
    first = game.shift.orders[0]
    game.advance(first.placed_at)
    game.click_order(first.id)
    game.bake("Fast")
    game.advance(10)  # long enough for every pizza type
    screen.draw(game, started=True)
    return screen, game, first.id


def test_double_click_does_not_unselect():
    screen, game, order_id = make_ready_pizza_game()
    x, y = grid_to_pixel(game.shift.find_order(order_id).address)
    screen.handle_click(game, x, y, now_ms=1000)
    screen.handle_click(game, x, y, now_ms=1100)  # double click: ignored
    assert game.selected == [order_id]
    screen.handle_click(game, x, y, now_ms=1600)  # a real second click
    assert game.selected == []


def test_click_slightly_next_to_pizza():
    screen, game, order_id = make_ready_pizza_game()
    x, y = grid_to_pixel(game.shift.find_order(order_id).address)
    screen.handle_click(game, x + 15, y - 15, now_ms=1000)  # on the badge
    assert game.selected == [order_id]


def test_fonts_are_in_the_project():
    for name in FONT_FILES.values():
        assert (FONT_DIR / name).exists(), name


def test_mouse_in_bigger_window_maps_to_game_pixels():
    pygame.init()
    screen = Screen(pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE)))
    screen.draw(Game(seed=1), started=False)  # double size: browser version
    assert screen.to_logical(WIDTH, HEIGHT) == (WIDTH // 2, HEIGHT // 2)
    screen.set_window(pygame.display.set_mode((1600, 1200)))  # other shape
    screen.draw(Game(seed=1), started=False)
    left, top = screen.view.topleft
    assert left == 0 and top > 0  # bars above and below the game
    assert screen.to_logical(left, top) == (0, 0)


if __name__ == "__main__":
    # run every function whose name starts with "test_"
    tests = [func for name, func in list(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print(f"All {len(tests)} tests passed")
