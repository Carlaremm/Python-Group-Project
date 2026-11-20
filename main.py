"""Start Pizza Rush: uv run main.py

This file runs the game loop: read keys and clicks, move the clock, draw,
and save the highscore when a shift is over.

The loop is async so the same file also runs in the browser (web/index.html):
there it has to give the browser time to draw after every frame.
"""

import asyncio
import sys
import time

import pygame

from highscores import add_score, top_scores
from screen import HEIGHT, SCALE, WIDTH, Screen
from ui import Game

SEED = 1  # same seed = same shift; change it for a different shift
FPS = 30  # frames per second
WEB = sys.platform == "emscripten"  # True when the game runs in the browser

BAKER_KEYS = {
    pygame.K_1: "Fast",
    pygame.K_2: "Normal",
    pygame.K_3: "Careful",
    pygame.K_KP1: "Fast",  # number pad works too
    pygame.K_KP2: "Normal",
    pygame.K_KP3: "Careful",
}
VEHICLE_KEYS = {pygame.K_b: "Bike", pygame.K_m: "Motorbike", pygame.K_c: "Car"}
LEVEL_KEYS = {pygame.K_e: "Easy", pygame.K_n: "Normal", pygame.K_h: "Hard"}


def save_highscore(game: Game) -> None:
    """Save the finished shift once and load the top 5 for the results screen."""
    level = game.level.name
    game.highscore_place = add_score(level, game.shift.result(), game.seed)
    game.highscores = top_scores(level)
    game.score_saved = True


def open_window(full: bool) -> pygame.Surface:
    """Window in normal size or full screen.

    In the browser the page shrinks the picture to fit, so the game is drawn
    at double size there: sharp on high-resolution screens.
    """
    if WEB:
        return pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
    if full:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode((WIDTH, HEIGHT))


async def run(seed: int = SEED) -> None:
    """Open the window and play shifts until the player quits."""
    pygame.init()
    pygame.display.set_caption("Pizza Rush")
    full = False  # full screen on or off (key F)
    screen = Screen(open_window(full))
    hand = False  # mouse pointer is a hand over buttons
    clock = pygame.time.Clock()
    game = Game(seed=seed)
    started = False  # the start screen is shown until SPACE is pressed
    running = True
    last = time.perf_counter()
    while running:
        if WEB:
            await asyncio.sleep(1 / FPS)  # the browser draws while we wait
        else:
            clock.tick(FPS)
            await asyncio.sleep(0)
        now = time.perf_counter()
        seconds = min(now - last, 0.25)  # a hidden browser tab does not skip ahead
        last = now
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key == pygame.K_ESCAPE and not WEB:  # a web page cannot close
                    if full:  # Esc first leaves full screen
                        full = False
                        screen.set_window(open_window(full))
                    else:
                        running = False
                elif key == pygame.K_f and not WEB:
                    full = not full
                    screen.set_window(open_window(full))
                elif not started:  # start screen: choose a level, then start
                    if key in LEVEL_KEYS:
                        game = Game(seed=seed, level=LEVEL_KEYS[key])
                    started = key == pygame.K_SPACE
                elif game.finished:  # results screen
                    if key == pygame.K_r:
                        game = Game(seed=seed, level=game.level.name)
                    elif key == pygame.K_SPACE:
                        game = Game(seed=seed, level=game.level.name)
                        started = False
                elif key == pygame.K_r:
                    game = Game(seed=seed, level=game.level.name)
                elif key == pygame.K_p:
                    game.paused = not game.paused
                elif key in BAKER_KEYS:
                    game.bake(BAKER_KEYS[key])
                elif key in VEHICLE_KEYS:
                    game.dispatch(VEHICLE_KEYS[key])
            elif event.type == pygame.MOUSEMOTION:
                screen.mouse = screen.to_logical(*event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # only the left button: trackpad scrolling also sends
                # MOUSEBUTTONDOWN events (buttons 4 and 5) that are no clicks
                x, y = screen.to_logical(*event.pos)
                if not started:
                    action = screen.handle_click(game, x, y, menu=True)
                    if action == "start":
                        started = True
                    elif action:
                        game = Game(seed=seed, level=action)
                elif not game.finished:
                    screen.handle_click(game, x, y)
        if started:
            game.advance(seconds / game.level.seconds_per_minute)
            if game.finished and not game.score_saved:
                save_highscore(game)
        screen.draw(game, started)
        if screen.hovered() != hand:  # hand pointer over things to click
            hand = not hand
            cursor = pygame.SYSTEM_CURSOR_HAND if hand else pygame.SYSTEM_CURSOR_ARROW
            try:
                pygame.mouse.set_cursor(cursor)
            except pygame.error:  # some systems have no hand pointer
                pass
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(run())
