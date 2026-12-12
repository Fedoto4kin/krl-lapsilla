"""Intro doodles. Sky travels left to right; ground sways in place.

Ground coordinates stay explicit: x, y are the bottom-left corner as fractions
of the window (y from the bottom), size is a fraction of the shorter side.
Sky x is a phase on a loop, not a fixed corner.
"""

import math
import random
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from PIL import Image as PILImage

from paths import asset_path, load_data
from builds.profile import app_profile
from runtime_settings import map_margin_left
from widgets.attribution_panel import band_top
from widgets.ui_style import UIStyle

# Map tiles are black ink on an opaque white sheet. Knock the sheet out so
# overlapping doodles show the line only, not a white square.
_INK = (23, 21, 22)
_PAPER = 248
_TEXTURES = {}

# id, x, y, size,
# sway_x (доля ширины), period_x, phase_x,
# sway_y (доля высоты), period_y, phase_y.
# Деревья и холм с водой качаются слабее. Оси не синхронны.
_GROUND = (
    ("tracks_mirror", 0.07, 0.27, 0.06, 0.014, 15.0, 0.6, 0.006, 21.0, 1.1),
    ("pines_pair", 0.09, 0.49, 0.19, 0.006, 18.0, 0.4, 0.005, 11.0, 1.8),
    ("pines_hill", 0.80, 0.69, 0.18, 0.005, 22.0, 1.3, 0.004, 14.0, 0.2),
    ("deer", 0.78, 0.32, 0.14, 0.012, 16.0, 2.2, 0.011, 9.0, 2.8),
    ("deer_mirror", 0.96, 0.236, 0.147, 0.012, 17.0, 0.4, 0.011, 10.5, 1.1),
    ("tracks", 0.94, 0.56, 0.08, 0.014, 15.0, 0.6, 0.006, 21.0, 1.1),
    ("hill_water", 0.30, 0.21, 0.24, 0.007, 26.0, 0.7, 0.003, 19.0, 1.4),
    ("fish_mirror", 0.39, 0.18, 0.11, 0.022, 13.0, 1.7, 0.014, 7.5, 0.5),
)
# Пустота под копытами в квадрате оленя: ниже этой доли чернил нет.
_DEER_HOOF = 18 / 168
# Ели на холме отодвинуты от заголовка вправо на 2/3 стороны спрайта.
_PINES_HILL_NUDGE = 2.0 / 3.0

# Старт с края, по высоте ± четверть окна. Не из центра.
# Угол — к противоположному верхнему, ± треть этого наклона.
# Пролёт ~25 с. Вторая птица присоединяется примерно к 1 из 4,
# иначе следующая стартует уже после ухода первой (пауза 1–3 с).
_BIRD_SIZE = 0.11
_BIRD_SPEED = 0.045  # доля ширины окна в секунду
_BIRD_Y_SPAN = 0.25
_BIRD_PAIR_CHANCE = 0.25
_BIRD_GAP = (1.0, 2.8)
_BIRD_JOIN = (0.4, 2.0)

_TICK = 1.0 / 30.0
# Окружность в пикселях, центр ниже окна. На экране верхняя дуга:
# вершина около 0.94 высоты, концы у боковых краёв (как оранжевая линия).
_ARC_RADIUS = 1.25  # доля высоты
_ARC_CY = -0.31  # доля высоты, центр окружности
_ARC_PASS = 120.0  # секунды видимого прохода
# Месяц идёт следом: длина дуги и ещё 10% прохода.
_SKY_GAP_FRAC = 0.10
_SUN_START = 0.28  # солнце уже в небе, не с левого края
_BODY_SIZE = 0.13


def _ink_texture(path):
    cached = _TEXTURES.get(path)
    if cached is not None:
        return cached
    sheet = PILImage.open(path).convert("RGBA")
    pix = sheet.load()
    width, height = sheet.size
    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pix[x, y]
            if alpha == 0:
                continue
            lum = (red + green + blue) / 3.0
            if lum >= _PAPER:
                pix[x, y] = (0, 0, 0, 0)
                continue
            # Pale fringe becomes faint ink, not a white veil.
            strength = min(1.0, (_PAPER - lum) / 190.0)
            pix[x, y] = (*_INK, int(alpha * strength))
    buf = BytesIO()
    sheet.save(buf, format="png")
    buf.seek(0)
    texture = CoreImage(buf, ext="png").texture
    texture.mag_filter = "linear"
    texture.min_filter = "linear"
    _TEXTURES[path] = texture
    return texture


class IntroMotifs(Widget):
    """Sky arc and drift above the titles; ground stays near its marks."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (1, 1))
        super().__init__(**kwargs)
        catalog = {
            tile["id"]: tile
            for tile in (load_data("map_tiles.json").get("tiles") or [])
        }
        self._ground = []
        for spec_row in _GROUND:
            tile_id = spec_row[0]
            spec = catalog.get(tile_id)
            if not spec:
                continue
            image = self._image(asset_path(spec["image"]))
            self._ground.append((tile_id, image, *spec_row[1:]))

        sun = catalog.get("sun")
        self._sun = self._image(asset_path(sun["image"])) if sun else None
        self._moon = self._image(asset_path("assets/images/ui/intro_moon.png"))
        # Птицы после неба — поверх земли, солнца и месяца.
        self._birds = []
        for tile_id, edge in (("bird", "left"), ("bird_mirror", "right")):
            spec = catalog.get(tile_id)
            if not spec:
                continue
            self._birds.append({
                "image": self._image(asset_path(spec["image"])),
                "edge": edge,
                "mode": "idle",
            })
        self._clock = None
        self._t0 = None
        self.bind(pos=self._place, size=self._place)

    def _image(self, source):
        image = Image(size_hint=(None, None), fit_mode="contain")
        image.texture = _ink_texture(source)
        self.add_widget(image)
        return image

    def start(self):
        self.stop()
        for bird in self._birds:
            bird["mode"] = "idle"
            bird["image"].opacity = 0
        self._t0 = Clock.get_time()
        self._clock = Clock.schedule_interval(self._place, _TICK)
        self._place()

    def stop(self):
        if self._clock is not None:
            self._clock.cancel()
            self._clock = None

    def on_parent(self, *_):
        parent = self.parent
        if parent is None:
            self.stop()
            return
        parent.bind(size=self._place, pos=self._place)
        self._place()

    def collide_point(self, x, y):
        return False

    def _elapsed(self):
        if self._t0 is None:
            return 0.0
        return Clock.get_time() - self._t0

    def _side(self, frac):
        return float(
            UIStyle.fit(frac, min_size=dp(56), max_size=dp(280), axis="min")
        )

    def _above_band(self):
        """Ниже этой линии копыта заходят на информационную рамку (киоск)."""
        clearance = float(UIStyle.BORDER_WIDTH) + dp(2)
        if not app_profile().intro_attributions():
            return float(UIStyle.PADDING_MD) - self.y + clearance
        return band_top() - self.y + clearance

    def _place(self, *_args):
        if self.width <= 0 or self.height <= 0:
            return
        t = self._elapsed()
        inset = float(map_margin_left())
        for (
            tile_id,
            image,
            fx,
            fy,
            frac,
            sway_x,
            period_x,
            phase_x,
            sway_y,
            period_y,
            phase_y,
        ) in self._ground:
            side = self._side(frac)
            image.size = (side, side)
            shift_x = sway_x * math.sin(2.0 * math.pi * t / period_x + phase_x)
            shift_y = sway_y * math.sin(2.0 * math.pi * t / period_y + phase_y)
            nx = min(1.0, max(0.0, fx + shift_x))
            y = self.y + fy * (self.height - side) + shift_y * self.height
            if tile_id == "deer_mirror":
                y = max(y, self._above_band() - side * _DEER_HOOF)
            x = self.x + inset + nx * (self.width - inset - side)
            if tile_id == "pines_hill":
                x += side * _PINES_HILL_NUDGE
            image.pos = (x, y)
        self._place_birds(t)
        self._place_bodies(t)

    def _launch_bird(self, bird, t):
        bird["mode"] = "fly"
        bird["t0"] = t
        bird["opened"] = False
        bird["oy"] = min(0.85, max(0.15, 0.50 + random.uniform(
            -_BIRD_Y_SPAN, _BIRD_Y_SPAN
        )))
        base = math.atan2(self.height, self.width)
        spread = random.uniform(-base / 3.0, base / 3.0)
        if bird["edge"] == "left":
            bird["ox"] = 0.0
            bird["angle"] = base + spread
        else:
            bird["ox"] = 1.0
            bird["angle"] = math.pi - (base + spread)

    def _hold_bird(self, bird, t, delay):
        bird["mode"] = "hold"
        bird["go"] = t + delay
        bird["image"].opacity = 0

    def _place_birds(self, t):
        """Left bird toward the upper right; mirror from the right edge."""
        if self._t0 is None or not self._birds:
            return
        for bird in self._birds:
            if bird["mode"] == "fly":
                self._step_bird(bird, t)
        flying = [b for b in self._birds if b["mode"] == "fly"]
        if len(flying) == 1 and len(self._birds) > 1 and not flying[0]["opened"]:
            flying[0]["opened"] = True
            other = next(b for b in self._birds if b is not flying[0])
            if other["mode"] == "idle" and random.random() < _BIRD_PAIR_CHANCE:
                self._hold_bird(other, t, random.uniform(*_BIRD_JOIN))
        if not flying:
            holding = [b for b in self._birds if b["mode"] == "hold"]
            if not holding:
                nxt = random.choice(self._birds)
                self._hold_bird(nxt, t, random.uniform(*_BIRD_GAP))
        for bird in self._birds:
            if bird["mode"] == "hold" and t >= bird["go"]:
                self._launch_bird(bird, t)

    def _step_bird(self, bird, t):
        image = bird["image"]
        side = self._side(_BIRD_SIZE)
        image.size = (side, side)
        flown = self.width * _BIRD_SPEED * (t - bird["t0"])
        cx = self.x + bird["ox"] * self.width + math.cos(bird["angle"]) * flown
        cy = self.y + bird["oy"] * self.height + math.sin(bird["angle"]) * flown
        image.pos = (cx - side * 0.5, cy - side * 0.5)
        image.opacity = 1
        margin = side * 0.8
        off = (
            cx < self.x - margin
            or cx > self.right + margin
            or cy < self.y - margin
            or cy > self.top + margin
        )
        if off and t - bird["t0"] > 0.4:
            bird["mode"] = "idle"
            image.opacity = 0

    def _sky_edges(self, cx, radius):
        """Upper intersections with the left and right edges, in radians."""

        def edge(x_edge):
            dx = x_edge - cx
            disc = radius * radius - dx * dx
            if disc <= 0:
                return math.pi if dx < 0 else 0.0
            return math.atan2(math.sqrt(disc), dx)

        left = edge(self.x)
        right = edge(self.right)
        if left < right:
            left, right = right, left
        return left, right

    def _place_bodies(self, t):
        side = self._side(_BODY_SIZE)
        radius = self.height * _ARC_RADIUS
        if radius <= 1 or side <= 0:
            return
        cx = self.x + self.width * 0.5
        cy = self.y + self.height * _ARC_CY
        left, right = self._sky_edges(cx, radius)
        span = left - right
        if span < 0.2:
            return
        omega = span / _ARC_PASS
        pad = (side * 0.55) / radius
        sun_ang = left - span * _SUN_START - omega * t
        lag = span * (1.0 + _SKY_GAP_FRAC)
        if self._sun is not None:
            self._place_body(
                self._sun, sun_ang, cx, cy, radius, left, right, pad, side
            )
        self._place_body(
            self._moon, sun_ang + lag, cx, cy, radius, left, right, pad, side
        )

    def _place_body(self, image, ang, cx, cy, radius, left, right, pad, side):
        """Center rides the circle. Off the upper arc the body is hidden."""
        a = ang % (2.0 * math.pi)
        if right <= a <= left:
            inset = min(a - right, left - a)
        elif a > left:
            inset = left - a
        else:
            inset = a - right
        if pad <= 0:
            opacity = 1.0 if inset >= 0 else 0.0
        else:
            opacity = max(0.0, min(1.0, (inset + pad) / pad))
        px = cx + radius * math.cos(ang)
        py = cy + radius * math.sin(ang)
        image.size = (side, side)
        image.pos = (px - side * 0.5, py - side * 0.5)
        image.opacity = opacity
