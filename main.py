"""Start Pizza Rush: uv run main.py

This file runs the game loop: read keys and clicks, move the clock, draw.
"""

import pygame

from screen import HEIGHT, WIDTH, Screen
from ui import SECONDS_PER_GAME_MINUTE, Game

SEED = 1  # same seed = same shift; change it for a different shift

BAKER_KEYS = {pygame.K_1: "Fast", pygame.K_2: "Normal", pygame.K_3: "Careful"}
VEHICLE_KEYS = {pygame.K_b: "Bike", pygame.K_m: "Motorbike", pygame.K_c: "Car"}


def run(seed: int = SEED) -> None:
    """Open the window and play shifts until the player quits."""
    pygame.init()
    pygame.display.set_caption("Pizza Rush")
    screen = Screen(pygame.display.set_mode((WIDTH, HEIGHT)))
    clock = pygame.time.Clock()
    game = Game(seed=seed)
    started = False  # the start screen is shown until SPACE is pressed
    running = True
    while running:
        seconds = clock.tick(30) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif not started:
                    started = event.key == pygame.K_SPACE
                elif event.key == pygame.K_r:
                    game = Game(seed=seed)
                elif event.key == pygame.K_p:
                    game.paused = not game.paused
                elif event.key in BAKER_KEYS and not game.finished:
                    game.bake(BAKER_KEYS[event.key])
                elif event.key in VEHICLE_KEYS and not game.finished:
                    game.dispatch(VEHICLE_KEYS[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if not started:
                    started = True
                elif not game.finished:
                    screen.handle_click(game, *event.pos)
        if started:
            game.advance(seconds / SECONDS_PER_GAME_MINUTE)
        screen.draw(game, started)
    pygame.quit()


if __name__ == "__main__":
    run()
