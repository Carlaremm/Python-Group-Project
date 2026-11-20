"""Drawing for Pizza Rush: start screen, city map, side panel and results.

Only drawing happens here. What the player clicks is passed on to the Game
in ui.py, which passes it to the rules in logic.py.

Everything is drawn at twice the size (SCALE) on a big canvas and then shown
in the window. On a normal window this smooths all edges; in the browser and
in full screen the extra pixels make the game sharp on high-resolution
screens. All positions in this file are "logical" pixels of a 1280 x 724
screen; the drawing helpers multiply them by SCALE.
"""

import math
from pathlib import Path

import pygame

from events import active_events
from logic import SHOP, Vehicle
from roads import Road
from ui import (
    CELL,
    END_MINUTE,
    GRID,
    LEVELS,
    MAP_SIZE,
    MARGIN,
    SHIFT_MINUTES,
    Game,
    grid_to_pixel,
    pixel_to_grid,
    position_at,
)

# ---------- layout ----------
WIDTH, HEIGHT = 1280, MARGIN + MAP_SIZE + 84
PANEL_X = MARGIN * 2 + MAP_SIZE
PANEL_W = WIDTH - PANEL_X - MARGIN
SCALE = 2  # canvas pixels per logical pixel
PANEL_CARDS = [  # header, orders, kitchen, vehicles
    pygame.Rect(PANEL_X, MARGIN, PANEL_W, 92),
    pygame.Rect(PANEL_X, 130, PANEL_W, 266),
    pygame.Rect(PANEL_X, 408, PANEL_W, 98),
    pygame.Rect(PANEL_X, 518, PANEL_W, 98),
]

FONT_DIR = Path(__file__).parent / "assets" / "fonts"
FONT_FILES = {
    "regular": "Inter-Regular.ttf",
    "semibold": "Inter-SemiBold.ttf",
    "bold": "Inter-Bold.ttf",
    "display": "InterDisplay-ExtraBold.ttf",
}

Colour = tuple[int, int, int]

# ---------- colours (red, green, blue) ----------
BG = (246, 242, 235)
CARD = (255, 255, 255)
LINE = (233, 226, 215)
INK = (34, 30, 28)
MUTED = (122, 114, 106)
FAINT = (168, 160, 150)
TOMATO = (218, 72, 54)
TOMATO_DARK = (168, 42, 32)
BASIL = (52, 140, 88)
CHEESE = (226, 150, 30)
SKY = (52, 116, 206)
SOFT: dict[Colour, Colour] = {  # light background for each accent colour
    TOMATO: (253, 234, 230),
    BASIL: (227, 243, 233),
    CHEESE: (253, 241, 216),
    SKY: (228, 238, 251),
    MUTED: (240, 236, 230),
}
SHADOW = (60, 40, 20)

# the city
GROUND = (237, 233, 225)
ROAD = (255, 255, 255)
ROAD_EDGE = (221, 214, 203)
LANE = (230, 224, 214)
BUILDING = (226, 219, 208)
BUILDING_TOP = (243, 239, 232)
ROOF_TONES = [(243, 239, 232), (238, 231, 222), (246, 241, 235), (235, 229, 221)]
PARK = (206, 228, 196)
TREE = (118, 176, 102)
TREE_LIGHT = (150, 198, 132)
WATER = (176, 210, 238)
WATER_LIGHT = (200, 224, 245)
CRANE = (232, 132, 52)
CONTAINERS = [(214, 88, 70), (72, 122, 196), (240, 184, 72), (98, 160, 104)]
JAM_CAR = (120, 118, 126)
RAIN = (90, 130, 200)

# pizzas
CRUST = (226, 170, 96)
CRUST_DARK = (196, 136, 70)
CHEESE_TOP = (252, 216, 122)
PEPPERONI = (196, 58, 42)

# special blocks: (x, y) of the block's lower left crossing
BLOCK_KIND = {(-1, 2): "alster", (0, 2): "alster", (-1, 3): "alster", (0, 3): "alster"}
DISTRICTS = {
    "ALTONA": (-5, 0),
    "EIMSBÜTTEL": (-4, 3),
    "ALSTER": (-1, 2),
    "WINTERHUDE": (2, 4),
    "BARMBEK": (3, 1),
    "ST. PAULI": (-3, -2),
    "HAFENCITY": (1, -3),
    "HAFEN": (-4, -5),
}

STATUS_COLOUR = {"waiting": TOMATO, "oven": CHEESE, "ready": BASIL, "on way": SKY}
STATUS_LABEL = {
    "waiting": "To bake",
    "oven": "In oven",
    "ready": "Ready",
    "on way": "On the way",
}
BAKER_KEY = {"Fast": "1", "Normal": "2", "Careful": "3"}
VEHICLE_KEY = {"Bike": "B", "Motorbike": "M", "Car": "C"}
LEVEL_KEY = {"Easy": "E", "Normal": "N", "Hard": "H"}
LEVEL_COLOUR = {"Easy": BASIL, "Normal": CHEESE, "Hard": TOMATO}
DASH = "\u2013"  # en dash, as a code so it is not mixed up with "-"
DOUBLE_CLICK_MS = 350  # a second click on the same order within this time is ignored


def to_pixel(gx: float, gy: float) -> tuple[float, float]:
    """Logical screen point of a (possibly in-between) grid position."""
    x = MARGIN + (gx + GRID) * CELL + CELL / 2
    y = MARGIN + (GRID - gy) * CELL + CELL / 2
    return x, y


def mix(a: Colour, b: Colour, share: float) -> Colour:
    """Colour between a (share 0) and b (share 1)."""
    return (
        int(a[0] + (b[0] - a[0]) * share),
        int(a[1] + (b[1] - a[1]) * share),
        int(a[2] + (b[2] - a[2]) * share),
    )


class Screen:
    """Draws the game and remembers where the clickable things are."""

    def __init__(self, window: pygame.Surface):
        self.window = window
        self.canvas = pygame.Surface((WIDTH * SCALE, HEIGHT * SCALE))
        self.fonts: dict[tuple[str, int], pygame.font.Font] = {}
        self.shadows: dict[tuple[int, int, int, int], pygame.Surface] = {}
        self.buttons: list[tuple[pygame.Rect, str, str]] = []  # rect, kind, value
        self.city: pygame.Surface | None = None  # the static map, drawn once
        self.pizza_spots: list[tuple[int, int, int]] = []  # x, y, order id
        self.last_click: tuple[int, int] = (-1, -DOUBLE_CLICK_MS)  # order id, ms
        self.mouse: tuple[int, int] = (-1, -1)  # logical mouse position (hover)
        self.view = pygame.Rect(0, 0, WIDTH, HEIGHT)  # where the game is in the window
        self.rain_veil: pygame.Surface | None = None  # blue tint for rain, made once

    # ---------- window and mouse ----------
    def set_window(self, window: pygame.Surface) -> None:
        """New window surface, e.g. after switching to full screen."""
        self.window = window

    def to_logical(self, x: int, y: int) -> tuple[int, int]:
        """Window pixel -> logical game pixel (window size and full screen)."""
        factor = self.view.width / WIDTH
        return int((x - self.view.x) / factor), int((y - self.view.y) / factor)

    def hovered(self) -> bool:
        """True if the mouse is over something clickable (for the hand cursor)."""
        if any(rect.collidepoint(self.mouse) for rect, _, _ in self.buttons):
            return True
        mx, my = self.mouse
        return any(
            (mx - x) ** 2 + (my - y) ** 2 <= 24**2 for x, y, _ in self.pizza_spots
        )

    def present(self) -> None:
        """Show the canvas in the window: as it is, or scaled to fit."""
        win_w, win_h = self.window.get_size()
        if (win_w, win_h) == self.canvas.get_size():
            self.window.blit(self.canvas, (0, 0))
            self.view = pygame.Rect(0, 0, win_w, win_h)
        else:
            factor = min(win_w / WIDTH, win_h / HEIGHT)
            size = (int(WIDTH * factor), int(HEIGHT * factor))
            self.view = pygame.Rect(0, 0, *size)
            self.view.center = (win_w // 2, win_h // 2)
            if (win_w, win_h) != size:
                self.window.fill(BG)  # bars around the game in full screen
            self.window.blit(pygame.transform.smoothscale(self.canvas, size), self.view)
        pygame.display.flip()

    # ---------- drawing tools (logical pixels in, canvas pixels out) ----------
    def font(self, size: float, weight: str = "regular") -> pygame.font.Font:
        key = (weight, round(size * SCALE))
        if key not in self.fonts:
            path = FONT_DIR / FONT_FILES[weight]
            if path.exists():
                self.fonts[key] = pygame.font.Font(str(path), key[1])
            else:  # fonts missing: pygame's own font, a bit bigger
                self.fonts[key] = pygame.font.Font(None, int(key[1] * 1.35))
        return self.fonts[key]

    def text(
        self,
        words: str,
        x: float,
        y: float,
        colour: Colour = INK,
        size: float = 15,
        weight: str = "regular",
        align: str = "left",
        target: pygame.Surface | None = None,
    ) -> float:
        """Write text with its top at y. Returns the width in logical pixels."""
        image = self.font(size, weight).render(words, True, colour)
        width = image.get_width() / SCALE
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        (target or self.canvas).blit(image, (round(x * SCALE), round(y * SCALE)))
        return width

    def text_width(self, words: str, size: float, weight: str = "regular") -> float:
        return self.font(size, weight).size(words)[0] / SCALE

    def rect(
        self,
        colour: Colour,
        rect: tuple[float, float, float, float] | pygame.Rect,
        radius: float = 0,
        width: float = 0,
        target: pygame.Surface | None = None,
    ) -> None:
        x, y, w, h = rect
        scaled = pygame.Rect(
            round(x * SCALE), round(y * SCALE), round(w * SCALE), round(h * SCALE)
        )
        pygame.draw.rect(
            target or self.canvas,
            colour,
            scaled,
            round(width * SCALE),
            border_radius=round(radius * SCALE),
        )

    def circle(
        self,
        colour: Colour,
        centre: tuple[float, float],
        radius: float,
        width: float = 0,
        target: pygame.Surface | None = None,
    ) -> None:
        point = (centre[0] * SCALE, centre[1] * SCALE)
        pygame.draw.circle(
            target or self.canvas, colour, point, radius * SCALE, round(width * SCALE)
        )

    def line(
        self,
        colour: Colour,
        a: tuple[float, float],
        b: tuple[float, float],
        width: float = 1,
        target: pygame.Surface | None = None,
    ) -> None:
        surface = target or self.canvas
        start, end = (a[0] * SCALE, a[1] * SCALE), (b[0] * SCALE, b[1] * SCALE)
        pygame.draw.line(surface, colour, start, end, max(1, round(width * SCALE)))
        if width >= 2:  # round ends
            for point in (start, end):
                pygame.draw.circle(surface, colour, point, width * SCALE / 2)

    def polygon(
        self,
        colour: Colour,
        points: list[tuple[float, float]],
        width: float = 0,
        target: pygame.Surface | None = None,
    ) -> None:
        scaled = [(x * SCALE, y * SCALE) for x, y in points]
        pygame.draw.polygon(target or self.canvas, colour, scaled, round(width * SCALE))

    def shadow(
        self,
        rect: tuple[float, float, float, float] | pygame.Rect,
        radius: float,
        depth: int = 6,
        target: pygame.Surface | None = None,
    ) -> None:
        """Soft shadow under a card or button (blurred, drawn once and cached)."""
        x, y, w, h = rect
        key = (round(w), round(h), round(radius), depth)
        if key not in self.shadows:
            blur = depth * 2
            surface = pygame.Surface(
                ((w + 2 * blur) * SCALE, (h + 2 * blur) * SCALE), pygame.SRCALPHA
            )
            box = pygame.Rect(blur * SCALE, blur * SCALE, w * SCALE, h * SCALE)
            pygame.draw.rect(
                surface, (*SHADOW, 34), box, border_radius=round(radius * SCALE)
            )
            small = pygame.transform.smoothscale(
                surface,
                (max(1, surface.get_width() // 8), max(1, surface.get_height() // 8)),
            )
            image = pygame.transform.smoothscale(small, surface.get_size())
            self.shadows[key] = (
                image.convert_alpha() if pygame.display.get_surface() else image
            )
        blur = depth * 2
        (target or self.canvas).blit(
            self.shadows[key], ((x - blur) * SCALE, (y - blur + depth / 2) * SCALE)
        )

    def card(
        self, rect: pygame.Rect, title: str = "", hint: str = "", ready: bool = False
    ) -> None:
        """White card with a soft shadow. ready=True: already in the backdrop."""
        if not ready:
            self.shadow(rect, 16, depth=5)
            self.rect(CARD, rect, radius=16)
        if title:
            width = self.text(title, rect.x + 18, rect.y + 15, INK, 17, "bold")
            if hint:
                self.text(hint, rect.x + 28 + width, rect.y + 17, FAINT, 13)

    def pill(
        self,
        words: str,
        x: float,
        y: float,
        colour: Colour,
        filled: bool = False,
        size: float = 12,
    ) -> float:
        """Small rounded label. Returns its width."""
        width = self.text_width(words, size, "semibold") + 16
        background = colour if filled else SOFT.get(colour, LINE)
        self.rect(background, (x, y, width, size + 10), radius=(size + 10) / 2)
        self.text(words, x + 8, y + 4, CARD if filled else colour, size, "semibold")
        return width

    def button(
        self,
        rect: pygame.Rect,
        title: str,
        subtitle: str,
        kind: str,
        value: str,
        tip: bool = False,
        off: bool = False,
        key: str = "",
    ) -> None:
        hover = rect.collidepoint(self.mouse) and not off
        if not off:
            self.shadow(rect, 12, depth=3 if hover else 2)
        fill = (247, 244, 239) if off else (mix(CARD, BG, 0.5) if hover else CARD)
        self.rect(fill, rect, radius=12)
        if tip:
            self.rect(BASIL, rect, radius=12, width=2)
            self.pill("TIP", rect.right - 46, rect.y + 8, BASIL, filled=True, size=10)
        elif hover:
            self.rect(LINE, rect, radius=12, width=1.5)
        colour = FAINT if off else INK
        x = rect.x + 12
        if key:  # keyboard key in a small square
            self.rect(BG if not off else LINE, (x, rect.y + 10, 22, 22), radius=6)
            self.text(key, x + 11, rect.y + 13, MUTED, 13, "bold", align="center")
            x += 30
        self.text(title, x, rect.y + 11, colour, 15, "semibold")
        self.text(subtitle, rect.x + 12, rect.y + 36, FAINT if off else MUTED, 12)
        self.buttons.append((rect, kind, value))

    # ---------- whole screens ----------
    def draw(self, game: Game, started: bool) -> None:
        self.buttons = []
        if started and not game.finished:
            if self.city is None:  # background, map and cards never change
                self.city = self.draw_city()
            self.canvas.blit(self.city, (0, 0))
        else:
            self.canvas.fill(BG)
        if not started:
            self.pizza_spots = []
            self.draw_start(game)
        elif game.finished:
            self.pizza_spots = []
            self.draw_results(game)
        else:
            self.draw_map(game)
            self.draw_events(game)
            self.draw_panel(game)
        self.present()

    def draw_start(self, game: Game) -> None:
        centre = WIDTH / 2
        self.draw_background_pizzas()
        self.draw_pizza(centre - 222, 86, TOMATO, size=1.7)
        self.text("Pizza Rush", centre + 30, 50, INK, 64, "display", align="center")
        self.text(
            "Run the kitchen and the delivery fleet of a Hamburg pizzeria "
            "for one busy shift.",
            centre,
            134,
            MUTED,
            18,
            align="center",
        )
        steps = [
            (
                "1",
                "Bake",
                TOMATO,
                [
                    "Click a red order, then press",
                    "1, 2 or 3 for a baker.",
                    "Fast is quick but burns more.",
                ],
            ),
            (
                "2",
                "Deliver",
                BASIL,
                [
                    f"Click ready pizzas {DASH} several",
                    "clicks make one trip.",
                    "Send with B, M or C.",
                ],
            ),
            (
                "3",
                "Keep it warm",
                CHEESE,
                [
                    "Warm: full price and a tip.",
                    "Lukewarm: half price.",
                    "Cold: no money at all.",
                ],
            ),
        ]
        width, gap = 360, 24
        left = centre - (3 * width + 2 * gap) / 2
        for i, (number, title, colour, lines) in enumerate(steps):
            rect = pygame.Rect(round(left + i * (width + gap)), 178, width, 150)
            self.card(rect)
            self.circle(SOFT[colour], (rect.x + 36, rect.y + 36), 18)
            self.text(
                number, rect.x + 36, rect.y + 25, colour, 18, "bold", align="center"
            )
            self.text(title, rect.x + 66, rect.y + 24, INK, 20, "bold")
            for j, line in enumerate(lines):
                self.text(line, rect.x + 24, rect.y + 70 + j * 22, MUTED, 15)
        self.text("Choose your level", centre, 354, INK, 20, "bold", align="center")
        for i, level in enumerate(LEVELS.values()):
            box = pygame.Rect(round(left + i * (width + gap)), 388, width, 76)
            chosen = level.name == game.level.name
            colour = LEVEL_COLOUR[level.name]
            hover = box.collidepoint(self.mouse)
            self.shadow(box, 14, depth=4 if hover or chosen else 2)
            self.rect(SOFT[colour] if chosen else CARD, box, radius=14)
            if chosen:
                self.rect(colour, box, radius=14, width=2.5)
            self.rect(
                BG if not chosen else CARD, (box.x + 18, box.y + 16, 26, 26), radius=7
            )
            self.text(
                LEVEL_KEY[level.name],
                box.x + 31,
                box.y + 21,
                MUTED,
                14,
                "bold",
                align="center",
            )
            self.text(level.name, box.x + 56, box.y + 17, colour, 21, "bold")
            if chosen:
                self.pill("Selected", box.right - 92, box.y + 18, colour, filled=True)
            self.text(level.description, box.x + 18, box.y + 50, MUTED, 13)
            self.buttons.append((box, "level", level.name))
        notes = (
            "Watch out for traffic jams, rain, closed streets, a sick baker "
            "and rush hour. "
            "Green TIP frames recommend a baker and a vehicle."
        )
        self.text(notes, centre, 492, MUTED, 15, align="center")
        self.text(
            f"At the end you play against the computer {DASH} can you beat it?",
            centre,
            514,
            MUTED,
            15,
            align="center",
        )
        start = pygame.Rect(round(centre - 170), 556, 340, 58)
        hover = start.collidepoint(self.mouse)
        self.shadow(start, 29, depth=8 if hover else 6)
        self.rect(TOMATO_DARK if hover else TOMATO, start, radius=29)
        self.text("Start the shift", centre, 573, CARD, 21, "bold", align="center")
        self.buttons.append((start, "start", ""))
        self.text("or press SPACE", centre, 626, FAINT, 13, align="center")
        hint = (
            "E / N / H  level     P  pause     R  restart     "
            "F  full screen     Esc  quit"
        )
        self.text(hint, centre, 676, FAINT, 13, align="center")

    def draw_background_pizzas(self) -> None:
        """A few large, very faint pizzas as decoration on the start screen."""
        for x, y, size in [
            (70, 120, 3.2),
            (1210, 600, 3.6),
            (1180, 90, 2.0),
            (110, 640, 2.2),
        ]:
            self.circle(mix(BG, CRUST, 0.10), (x, y), 18 * size)
            self.circle(mix(BG, CHEESE_TOP, 0.12), (x, y), 14 * size)

    # ---------- the city map ----------
    def draw_map(self, game: Game) -> None:
        events = active_events(game.shift.events, game.now)
        kinds = {event.kind for event in events}
        if "traffic jam" in kinds:
            self.draw_traffic(game.now)
        for event in events:
            if event.roads:
                self.draw_closure(event.kind, event.roads)
        self.draw_shop(*grid_to_pixel(SHOP))
        self.pizza_spots = []
        for order_id in game.visible_orders():
            x, y = grid_to_pixel(game.shift.find_order(order_id).address)
            colour = STATUS_COLOUR[game.status(order_id)]
            chosen = order_id == game.bake_target or order_id in game.selected
            if chosen:  # pulsing ring around the customer
                radius = 25 + 3 * math.sin(game.now * 6)
                self.circle(SOFT[colour], (x, y), radius)
            hover = (self.mouse[0] - x) ** 2 + (self.mouse[1] - y) ** 2 <= 24**2
            self.draw_pizza(
                x,
                y,
                colour,
                label=str(order_id),
                selected=chosen,
                size=1.12 if hover else 1.0,
            )
            self.pizza_spots.append((x, y, order_id))
        for trip in game.trips:
            gx, gy = position_at(trip.points, game.now)
            self.draw_vehicle(trip.vehicle, *to_pixel(gx, gy))
        if "rain" in kinds:
            self.draw_rain(game.now)

    def draw_city(self) -> pygame.Surface:
        """Everything that never moves: drawn once, then reused every frame.

        Background, the map with houses, parks, water and roads, and the
        empty white cards of the side panel.
        """
        city = pygame.Surface((WIDTH * SCALE, HEIGHT * SCALE))
        if pygame.display.get_surface():
            city = city.convert()  # same pixel format as the window: faster
        city.fill(BG)
        at = to_pixel
        self.shadow((MARGIN, MARGIN, MAP_SIZE, MAP_SIZE), 18, depth=6, target=city)
        for card in PANEL_CARDS:
            self.shadow(card, 16, depth=5, target=city)
            self.rect(CARD, card, radius=16, target=city)
        self.rect(GROUND, (MARGIN, MARGIN, MAP_SIZE, MAP_SIZE), radius=18, target=city)
        top, bottom = at(0, GRID)[1], at(0, -GRID)[1]
        left, right = at(-GRID, 0)[0], at(GRID, 0)[0]
        for gx in range(-GRID, GRID):  # blocks between the roads
            for gy in range(-GRID, GRID):
                x, y = at(gx, gy + 1)
                block = pygame.Rect(round(x + 9), round(y + 9), CELL - 18, CELL - 18)
                kind = BLOCK_KIND.get(
                    (gx, gy), "park" if (gx * 7 + gy * 3) % 9 == 0 else "houses"
                )
                if gy == -GRID:
                    kind = "harbour" if gx % 3 == 0 else "water"
                self.draw_block(city, block, kind, gx * 31 + gy * 17)
        for i in range(-GRID, GRID + 1):  # roads: grey edge, white surface, lane dashes
            x, y = at(i, i)
            for colour, width in ((ROAD_EDGE, 15), (ROAD, 12)):
                self.line(colour, (x, top), (x, bottom), width, target=city)
                self.line(colour, (left, y), (right, y), width, target=city)
        for i in range(-GRID, GRID + 1):
            x, y = at(i, i)
            k = top + 6
            while k < bottom - 6:
                self.line(LANE, (x, k), (x, min(k + 6, bottom)), 1.2, target=city)
                k += 14
            k = left + 6
            while k < right - 6:
                self.line(LANE, (k, y), (min(k + 6, right), y), 1.2, target=city)
                k += 14
        for name, (gx, gy) in DISTRICTS.items():
            x, y = at(gx + 0.5, gy + 0.5)
            width = self.text_width(name, 10, "bold")
            self.rect(
                CARD, (x - width / 2 - 6, y - 8, width + 12, 16), radius=8, target=city
            )
            self.text(name, x, y - 6, MUTED, 10, "bold", align="center", target=city)
        return city

    def draw_block(
        self, city: pygame.Surface, block: pygame.Rect, kind: str, n: int
    ) -> None:
        """One city block: buildings, a park, water or the harbour."""
        if kind in ("water", "harbour", "alster"):
            self.rect(WATER, block, radius=6, target=city)
            for k in range(3):  # little waves
                y = block.y + 9 + k * 9
                x = block.x + 5 + (k * 7 + n) % 12
                self.line(WATER_LIGHT, (x, y), (x + 8, y), 1.5, target=city)
            if kind == "harbour":  # quay with containers and a crane
                self.rect(
                    (196, 190, 180),
                    (block.x, block.bottom - 12, block.width, 12),
                    radius=3,
                    target=city,
                )
                for k, colour in enumerate(CONTAINERS):
                    self.rect(
                        colour,
                        (block.x + 3 + k * 6, block.bottom - 10, 5, 4),
                        radius=1,
                        target=city,
                    )
                    self.rect(
                        CONTAINERS[(k + 2) % 4],
                        (block.x + 3 + k * 6, block.bottom - 6, 5, 4),
                        radius=1,
                        target=city,
                    )
                self.line(
                    CRANE,
                    (block.right - 7, block.y + 4),
                    (block.right - 7, block.bottom - 10),
                    2.5,
                    target=city,
                )
                self.line(
                    CRANE,
                    (block.right - 22, block.y + 6),
                    (block.right - 3, block.y + 6),
                    2.5,
                    target=city,
                )
            return
        if kind == "park":
            self.rect(PARK, block, radius=8, target=city)
            for dx, dy, r in [
                (0.28, 0.3, 5.5),
                (0.7, 0.32, 6.5),
                (0.36, 0.72, 6),
                (0.74, 0.74, 5),
            ]:
                tree = (block.x + dx * block.width, block.y + dy * block.height)
                self.circle(
                    mix(PARK, (60, 90, 50), 0.25),
                    (tree[0] + 1, tree[1] + 1.5),
                    r,
                    target=city,
                )
                self.circle(TREE, tree, r, target=city)
                self.circle(
                    TREE_LIGHT, (tree[0] - r / 3, tree[1] - r / 3), r / 2.4, target=city
                )
            return
        # buildings: two to four rectangles with a soft shadow, varied heights
        layouts = [
            [(0, 0, 0.55, 0.5), (0.6, 0, 0.4, 0.5), (0, 0.56, 1, 0.44)],
            [(0, 0, 1, 0.42), (0, 0.48, 0.46, 0.52), (0.52, 0.48, 0.48, 0.52)],
            [(0, 0, 0.46, 1), (0.52, 0, 0.48, 0.46), (0.52, 0.52, 0.48, 0.48)],
            [
                (0, 0, 0.48, 0.48),
                (0.54, 0, 0.46, 0.48),
                (0, 0.54, 0.48, 0.46),
                (0.54, 0.54, 0.46, 0.46),
            ],
        ]
        for k, (fx, fy, fw, fh) in enumerate(layouts[n % len(layouts)]):
            house = (
                block.x + fx * block.width,
                block.y + fy * block.height,
                fw * block.width,
                fh * block.height,
            )
            self.rect(
                BUILDING,
                (house[0] + 1, house[1] + 1.5, house[2], house[3]),
                radius=3,
                target=city,
            )
            self.rect(
                ROOF_TONES[(n + k) % len(ROOF_TONES)], house, radius=3, target=city
            )

    def draw_rain(self, now: float) -> None:
        if self.rain_veil is None:
            veil = pygame.Surface((MAP_SIZE * SCALE, MAP_SIZE * SCALE), pygame.SRCALPHA)
            pygame.draw.rect(
                veil, (90, 130, 200, 38), veil.get_rect(), border_radius=18 * SCALE
            )
            self.rain_veil = veil
        self.canvas.blit(self.rain_veil, (MARGIN * SCALE, MARGIN * SCALE))
        for k in range(90):
            x = MARGIN + 4 + (k * 37) % (MAP_SIZE - 10)
            y = MARGIN + 2 + (k * 53 + now * 60) % (MAP_SIZE - 14)
            self.line(RAIN, (x, y), (x - 2.5, y + 8), 1.2)

    def draw_traffic(self, now: float) -> None:
        """Slowly moving grey cars on some roads during a traffic jam."""
        for k in range(14):
            line = (k * 7) % (2 * GRID + 1) - GRID
            along = ((k * 13 + now * 0.4) % (2 * GRID)) - GRID
            gx, gy = (along, line) if k % 2 else (line, along)
            x, y = to_pixel(gx, gy)
            w, h = (12, 7) if k % 2 else (7, 12)
            self.rect(JAM_CAR, (x - w / 2, y - h / 2, w, h), radius=2.5)

    def draw_closure(self, kind: str, roads: tuple[Road, ...]) -> None:
        """Red-white barrier on every closed road, sign in the middle."""
        middle = []
        for piece in roads:
            a, b = sorted(piece)
            start, end = to_pixel(*a), to_pixel(*b)
            self.line(TOMATO, start, end, 9)
            for k in range(1, 6, 2):  # white stripes
                f0, f1 = k / 6, (k + 0.6) / 6
                p0 = (
                    start[0] + (end[0] - start[0]) * f0,
                    start[1] + (end[1] - start[1]) * f0,
                )
                p1 = (
                    start[0] + (end[0] - start[0]) * f1,
                    start[1] + (end[1] - start[1]) * f1,
                )
                pygame.draw.line(
                    self.canvas,
                    CARD,
                    (p0[0] * SCALE, p0[1] * SCALE),
                    (p1[0] * SCALE, p1[1] * SCALE),
                    9 * SCALE,
                )
            middle.append(((start[0] + end[0]) / 2, (start[1] + end[1]) / 2))
        ends = sorted(p for piece in roads for p in piece)
        for corner in (ends[0], ends[-1]):  # traffic cones at both ends
            x, y = to_pixel(*corner)
            self.polygon(CHEESE, [(x - 6, y + 6), (x, y - 8), (x + 6, y + 6)])
            self.line(CARD, (x - 3, y), (x + 3, y), 1.5)
        x, y = middle[len(middle) // 2]
        self.shadow((x - 15, y - 15, 30, 30), 15, depth=3)
        if kind == "accident":
            self.circle(CARD, (x, y), 15)
            self.polygon(TOMATO, [(x, y - 10), (x - 10, y + 7), (x + 10, y + 7)])
            self.text("!", x, y - 6, CARD, 12, "bold", align="center")
        else:
            self.circle(CARD, (x, y), 15)
            self.rect(CHEESE, (x - 9, y - 9, 18, 18), radius=4)
            for k in range(3):  # stripes of a road works sign
                self.line(INK, (x - 6 + k * 5, y + 6), (x - 3 + k * 5, y - 6), 1.5)

    def draw_shop(self, x: float, y: float) -> None:
        self.shadow((x - 22, y - 22, 44, 44), 12, depth=5)
        self.rect(TOMATO, (x - 22, y - 22, 44, 44), radius=12)
        self.draw_slice(x, y + 2, 1.0)
        self.text("PIZZA", x, y + 26, TOMATO_DARK, 10, "bold", align="center")

    def draw_slice(self, x: float, y: float, size: float) -> None:
        """A white pizza slice icon (for the pizzeria)."""
        tip = (x, y + 10 * size)
        left, right = (x - 11 * size, y - 8 * size), (x + 11 * size, y - 8 * size)
        self.polygon(CARD, [tip, left, right])
        self.line(CARD, left, right, 4 * size)
        for dx, dy in [(-4, -3), (3, -4), (0, 3)]:
            self.circle(TOMATO, (x + dx * size, y + dy * size), 1.8 * size)

    def draw_pizza(
        self,
        x: float,
        y: float,
        ring: Colour,
        label: str = "",
        selected: bool = False,
        size: float = 1.0,
    ) -> None:
        """A pizza marker: coloured ring for the status, number badge."""
        self.shadow(
            (x - 18 * size, y - 18 * size, 36 * size, 36 * size), 18 * size, depth=3
        )
        if selected:
            self.circle(INK, (x, y), 21 * size)
        self.circle(CARD, (x, y), 18.5 * size)
        self.circle(ring, (x, y), 16.5 * size)
        self.circle(CRUST_DARK, (x, y), 12.5 * size)
        self.circle(CRUST, (x, y), 11.5 * size)
        self.circle(CHEESE_TOP, (x, y), 9 * size)
        for dx, dy in [(-3.5, -3), (4, -3.5), (0, 4.5), (4.5, 2.5), (-4, 3)]:
            self.circle(PEPPERONI, (x + dx * size, y + dy * size), 2 * size)
        if label:
            badge = (x + 15 * size, y - 15 * size)
            self.circle(CARD, badge, 10)
            self.circle(INK, badge, 8.5)
            self.text(label, badge[0], badge[1] - 6.5, CARD, 11, "bold", align="center")

    def draw_vehicle(self, name: str, x: float, y: float) -> None:
        """Round sign with a bike, motorbike or car."""
        self.shadow((x - 15, y - 15, 30, 30), 15, depth=4)
        self.circle(SKY, (x, y), 15)
        self.circle(CARD, (x, y), 13)
        if name == "Car":
            self.rect(SKY, (x - 9, y - 4, 18, 8), radius=3)
            self.rect(SKY, (x - 5, y - 8, 10, 5), radius=2)
            for dx in (-5, 5):
                self.circle(INK, (x + dx, y + 4.5), 2.6)
        else:
            for dx in (-5.5, 5.5):
                self.circle(INK, (x + dx, y + 3.5), 3.6, width=1.6)
            if name == "Motorbike":
                self.rect(SKY, (x - 5, y - 4, 10, 6), radius=2)
            else:
                self.line(SKY, (x - 5.5, y + 3.5), (x, y - 3), 1.6)
                self.line(SKY, (x, y - 3), (x + 5.5, y + 3.5), 1.6)
            self.line(INK, (x + 2, y - 6), (x + 6, y - 6), 1.6)

    def draw_events(self, game: Game) -> None:
        """Active events as labels under the map, two per row."""
        events = active_events(game.shift.events, game.now)
        y = MARGIN + MAP_SIZE + 12
        if not events:
            self.text(
                f"No events right now {DASH} smooth sailing.",
                MARGIN + 4,
                y + 4,
                FAINT,
                14,
            )
        width = (MAP_SIZE - 10) / 2
        for i, event in enumerate(events[:6]):
            x = MARGIN + (i % 2) * (width + 10)
            row = y + (i // 2) * 24
            self.rect(SOFT[CHEESE], (x, row, width, 20), radius=10)
            self.circle(CHEESE, (x + 11, row + 10), 4)
            name = event.kind.capitalize()
            if event.kind == "sick baker":
                name = f"{event.target} is sick"
            self.text(name, x + 22, row + 3, INK, 13, "semibold")
            self.text(
                f"until {event.end:.0f}",
                x + width - 10,
                row + 3,
                MUTED,
                13,
                align="right",
            )

    # ---------- the side panel ----------
    def draw_panel(self, game: Game) -> None:
        x, w = PANEL_X, PANEL_W
        tip_text, tip_baker, tip_vehicle = game.tip()
        header, orders, kitchen, fleet = PANEL_CARDS
        self.draw_header(game, header)
        self.draw_orders(game, orders)
        self.draw_kitchen(game, kitchen, tip_baker)
        self.draw_fleet(game, fleet, tip_vehicle)
        box = pygame.Rect(x, 630, w, 40)
        self.rect(SOFT[BASIL], box, radius=12)
        self.circle(BASIL, (x + 20, 650), 5)
        self.text(tip_text, x + 34, 641, INK, 14, "semibold")
        self.text(game.message, x + 4, 680, SKY, 13)
        self.text(
            "P pause   R restart   F full screen", x + w, 680, FAINT, 12, align="right"
        )

    def draw_header(self, game: Game, rect: pygame.Rect) -> None:
        self.card(rect, ready=True)
        self.text("MINUTE", rect.x + 20, rect.y + 16, FAINT, 11, "bold")
        width = self.text(
            f"{game.now:.0f}", rect.x + 20, rect.y + 30, INK, 32, "display"
        )
        self.text(f"/ {END_MINUTE}", rect.x + 26 + width, rect.y + 44, FAINT, 15)
        level = game.level.name
        self.pill(level, rect.x + 112, rect.y + 14, LEVEL_COLOUR[level])
        if game.paused:
            self.pill("Paused", rect.x + 180, rect.y + 14, MUTED, filled=True)
        bar = pygame.Rect(rect.x + 112, rect.y + 52, 200, 8)
        self.rect(LINE, bar, radius=4)
        done = max(8, bar.width * game.now / END_MINUTE)
        self.rect(TOMATO, (bar.x, bar.y, done, bar.height), radius=4)
        last = bar.x + bar.width * SHIFT_MINUTES / END_MINUTE
        self.line(INK, (last, bar.y - 4), (last, bar.bottom + 4), 1.5)
        self.text("last orders", last, bar.bottom + 6, FAINT, 10, align="center")
        profit = game.profit()
        colour = BASIL if profit >= 0 else TOMATO
        self.text(
            "PROFIT", rect.right - 20, rect.y + 16, FAINT, 11, "bold", align="right"
        )
        self.text(
            f"{profit:.2f} €",
            rect.right - 20,
            rect.y + 30,
            colour,
            30,
            "display",
            align="right",
        )
        stars = game.shift.stars
        rating = f"{sum(stars) / len(stars):.1f} stars" if stars else "no ratings yet"
        summary = f"{len(game.delivered)} delivered · {rating}"
        self.text(summary, rect.right - 20, rect.y + 68, MUTED, 12, align="right")

    def draw_orders(self, game: Game, rect: pygame.Rect) -> None:
        self.card(rect, "Orders", "click to select", ready=True)
        orders = game.visible_orders()
        if not orders:
            self.text(
                f"No open orders {DASH} waiting for customers …",
                rect.x + 18,
                rect.y + 54,
                FAINT,
                14,
            )
        for i, order_id in enumerate(orders[:8]):
            self.draw_order_row(game, order_id, rect.x + 10, rect.y + 46 + i * 27)
        if len(orders) > 8:
            more = f"+ {len(orders) - 8} more on the map"
            self.text(more, rect.x + 20, rect.bottom - 20, FAINT, 12)

    def draw_order_row(self, game: Game, order_id: int, x: int, y: int) -> None:
        order = game.shift.find_order(order_id)
        status = game.status(order_id)
        colour = STATUS_COLOUR[status]
        row = pygame.Rect(x, y, PANEL_W - 20, 25)
        chosen = order_id == game.bake_target or order_id in game.selected
        if chosen:
            self.rect(SOFT[colour], row, radius=8)
            self.rect(colour, row, radius=8, width=1.5)
        elif row.collidepoint(self.mouse):
            self.rect(BG, row, radius=8)
        self.buttons.append((row, "order", str(order_id)))
        self.text(f"#{order_id}", x + 10, y + 5, INK, 13, "bold")
        self.pill(STATUS_LABEL[status], x + 46, y + 2, colour)
        self.text(order.kind, x + 150, y + 5, INK, 13)
        if status == "oven":
            ready_at = game.shift.ready[order_id].ready_at
            self.text(f"ready at minute {ready_at:.0f}", x + 250, y + 5, MUTED, 12)
        elif status == "ready":
            warmth = game.shift.ready[order_id].temperature(game.now)
            track = pygame.Rect(x + 250, y + 9, 170, 7)
            self.rect(LINE, track, radius=3.5)
            share = max(0.04, warmth / 100)
            tone = BASIL if warmth >= 60 else CHEESE if warmth > 0 else FAINT
            self.rect(
                tone, (track.x, track.y, track.width * share, track.height), radius=3.5
            )
            self.text(
                f"{warmth:.0f} % warm", row.right - 10, y + 5, MUTED, 12, align="right"
            )
        elif status == "on way":
            arrives = game.arrives[order_id]
            self.text(f"arrives at minute {arrives:.0f}", x + 250, y + 5, MUTED, 12)

    def draw_kitchen(self, game: Game, rect: pygame.Rect, tip: str | None) -> None:
        self.card(rect, "Kitchen", "keys 1 · 2 · 3", ready=True)
        available = game.shift.available_bakers(game.now)
        width = (rect.width - 36 - 20) // 3
        for i, baker in enumerate(game.shift.bakers):
            sick = baker not in available
            if sick:
                state = "sick"
            elif baker.busy_until <= game.now:
                state = "free"
            else:
                state = f"busy until {baker.busy_until:.0f}"
            subtitle = f"burns {baker.burn_risk:.0%} · {state}"
            box = pygame.Rect(rect.x + 18 + i * (width + 10), rect.y + 42, width, 50)
            key = BAKER_KEY[baker.name]
            self.button(
                box,
                baker.name,
                subtitle,
                "baker",
                baker.name,
                baker.name == tip,
                sick,
                key,
            )

    def draw_fleet(self, game: Game, rect: pygame.Rect, tip: str | None) -> None:
        self.card(rect, "Vehicles", "keys B · M · C", ready=True)
        width = (rect.width - 36 - 20) // 3
        for i, vehicle in enumerate(game.shift.vehicles):
            box = pygame.Rect(rect.x + 18 + i * (width + 10), rect.y + 42, width, 50)
            self.draw_vehicle_button(game, vehicle, box, vehicle.name == tip)

    def draw_vehicle_button(
        self, game: Game, vehicle: Vehicle, box: pygame.Rect, tip: bool
    ) -> None:
        home = vehicle.busy_until <= game.now
        state = "home" if home else f"back at {vehicle.busy_until:.0f}"
        subtitle = (
            f"{vehicle.capacity} pizzas · {vehicle.cost_per_trip:.0f} € · {state}"
        )
        key = VEHICLE_KEY[vehicle.name]
        self.button(
            box, vehicle.name, subtitle, "vehicle", vehicle.name, tip, not home, key
        )

    # ---------- results ----------
    def draw_results(self, game: Game) -> None:
        player = game.shift.result()
        computer = game.computer or player
        won = player["profit"] > computer["profit"]
        centre = WIDTH / 2
        self.draw_background_pizzas()
        self.text("Shift over!", centre, 34, INK, 52, "display", align="center")
        colour = BASIL if won else TOMATO
        verdict = "You beat the computer!" if won else "The computer wins this time."
        width = self.text_width(verdict, 22, "bold") + 56
        banner = pygame.Rect(round(centre - width / 2), 104, round(width), 50)
        self.shadow(banner, 25, depth=6)
        self.rect(colour, banner, radius=25)
        self.text(verdict, centre, 117, CARD, 22, "bold", align="center")
        self.pill(
            f"Level {game.level.name}", centre - 50, 166, LEVEL_COLOUR[game.level.name]
        )
        self.draw_comparison(player, computer, pygame.Rect(40, 206, 760, 420))
        self.draw_highscores(game, pygame.Rect(820, 206, 420, 420))
        footer = "R  same level again        SPACE  menu        Esc  quit"
        self.text(footer, centre, 660, FAINT, 15, align="center")

    def draw_comparison(
        self, player: dict[str, float], computer: dict[str, float], card: pygame.Rect
    ) -> None:
        rows = [
            ("Profit", "profit", "{:.2f} €", "higher is better"),
            ("Pizzas delivered", "delivered", "{:.0f}", "higher is better"),
            ("Customer rating", "rating", "{:.1f} stars", "higher is better"),
            ("CO₂", "co2_kg", "{:.1f} kg", "lower is better"),
            ("Pizzas burnt", "burnt", "{:.0f}", "lower is better"),
        ]
        self.card(card, "You vs. the computer")
        legend_x = card.right - 24
        legend_x -= self.pill("Computer", legend_x - 84, card.y + 15, MUTED) + 8
        self.pill("You", legend_x - 44, card.y + 15, TOMATO, filled=True)
        for i, (label, key, form, hint) in enumerate(rows):
            y = card.y + 62 + i * 70
            if i:
                self.line(LINE, (card.x + 24, y - 12), (card.right - 24, y - 12), 1)
            self.text(label, card.x + 24, y + 2, INK, 17, "semibold")
            self.text(hint, card.x + 24, y + 26, FAINT, 12)
            biggest = max(abs(player[key]), abs(computer[key]), 1)
            for j, (values, colour) in enumerate(
                [(player, TOMATO), (computer, (196, 188, 178))]
            ):
                value = values[key]
                bar_y = y + 2 + j * 22
                length = max(6, 300 * abs(value) / biggest)
                self.rect(colour, (card.x + 250, bar_y, length, 16), radius=8)
                words = form.format(value)
                self.text(words, card.x + 260 + length, bar_y, INK, 13, "semibold")

    def draw_highscores(self, game: Game, card: pygame.Rect) -> None:
        self.card(card, f"Top 5 · {game.level.name}")
        place = game.highscore_place
        if place is not None:
            self.pill(
                f"New highscore: place {place}!",
                card.x + 18,
                card.y + 48,
                BASIL,
                filled=True,
            )
        if not game.highscores:
            self.text("No scores yet.", card.x + 20, card.y + 92, FAINT, 15)
        for i, score in enumerate(game.highscores):
            y = card.y + 84 + i * 66
            row = pygame.Rect(card.x + 12, y, card.width - 24, 58)
            if i + 1 == place:
                self.rect(SOFT[BASIL], row, radius=12)
            medal = [CHEESE, (170, 170, 178), CRUST_DARK][i] if i < 3 else LINE
            self.circle(medal, (row.x + 24, y + 29), 15)
            self.text(
                str(i + 1),
                row.x + 24,
                y + 20,
                CARD if i < 3 else MUTED,
                15,
                "bold",
                align="center",
            )
            self.text(f"{score['profit']:.2f} €", row.x + 52, y + 9, INK, 19, "bold")
            details = (
                f"{score['rating']:.1f} stars · {score['delivered']} pizzas · "
                f"{score['co2_kg']:.1f} kg CO₂"
            )
            self.text(details, row.x + 52, y + 34, MUTED, 12)
            self.text(score["date"], row.right - 12, y + 12, FAINT, 12, align="right")

    # ---------- clicks ----------
    def handle_click(
        self,
        game: Game,
        x: int,
        y: int,
        menu: bool = False,
        now_ms: int | None = None,
    ) -> str:
        """Pass a click (logical pixels) to the game. Returns "start", a level or "".

        menu=True on the start screen: only the buttons count, not the map.
        now_ms: time of the click in milliseconds (for the double-click guard).
        """
        now_ms = pygame.time.get_ticks() if now_ms is None else now_ms
        for rect, kind, value in self.buttons:
            if rect.collidepoint(x, y):
                if kind == "start":
                    return "start"
                if kind == "level":
                    return value
                if kind == "order":
                    self.click_order(game, int(value), now_ms)
                elif kind == "baker":
                    game.bake(value)
                elif kind == "vehicle":
                    game.dispatch(value)
                return ""
        if menu:
            return ""
        for px, py, order_id in reversed(self.pizza_spots):  # pizza on top first
            if (x - px) ** 2 + (y - py) ** 2 <= 24**2:
                self.click_order(game, order_id, now_ms)
                return ""
        position = pixel_to_grid(x, y)  # click next to a pizza: same crossing
        for order_id in game.visible_orders():
            if game.shift.find_order(order_id).address == position:
                self.click_order(game, order_id, now_ms)
                return ""
        return ""

    def click_order(self, game: Game, order_id: int, now_ms: int) -> None:
        """Select an order, but ignore a second click on it within 0.35 s.

        Without this guard a double click (or a shaky trackpad tap) would
        select a ready pizza and immediately unselect it again.
        """
        last_id, last_ms = self.last_click
        if order_id == last_id and now_ms - last_ms < DOUBLE_CLICK_MS:
            return
        self.last_click = (order_id, now_ms)
        game.click_order(order_id)
