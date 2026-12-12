"""Invite pulse: expanding rings, same rhythm as a map node."""

from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget

# First trail node on the game maps (emerald).
EMERALD = (0.11, 0.62, 0.46, 1)


class PulseDot(Widget):
    """Solid emerald point with the map-node invite wave above a label."""

    wave = NumericProperty(0.0)

    def __init__(self, color=EMERALD, **kwargs):
        super().__init__(**kwargs)
        self._rgb = color[:3]
        self._anim = None
        self._running = False
        self._gfx = False
        self._init_graphics()
        self.bind(pos=self._draw, size=self._draw, wave=self._draw)

    def _init_graphics(self):
        with self.canvas:
            self._blob_colors = []
            self._blobs = []
            self._ring_colors = []
            self._rings = []
            for _ in range(2):
                self._blob_colors.append(Color(1, 1, 1, 0))
                self._blobs.append(Ellipse())
                self._ring_colors.append(Color(1, 1, 1, 0))
                self._rings.append(Line(circle=(0, 0, 1), width=1))
            self._core_color = Color(1, 1, 1, 1)
            self._core = Ellipse()
        self._gfx = True
        self._draw()

    def start(self):
        self._running = True
        self._kick()

    def stop(self):
        self._running = False
        if self._anim is not None:
            self._anim.cancel(self)
            self._anim = None

    def _kick(self):
        if not self._running:
            return
        if self._anim is not None:
            self._anim.cancel(self)
            self._anim = None
        self.wave = 0.0
        anim = Animation(wave=1.0, duration=1.5)
        anim.bind(on_complete=self._on_cycle)
        self._anim = anim
        anim.start(self)

    def _on_cycle(self, *_):
        self._anim = None
        if self._running and self.parent is not None:
            self._kick()

    def on_parent(self, *_):
        if self.parent is None:
            self.stop()

    def collide_point(self, x, y):
        return False

    def _draw(self, *_):
        if not self._gfx or self.height <= 0:
            return
        cr, cg, cb = self._rgb
        cx = self.center_x
        cy = self.center_y
        side = min(self.width, self.height)
        r = side * 0.40
        core = r * 0.36
        # Travel past the row; the fade stays light, so the label stays readable.
        reach = side * 0.58

        wave = float(self.wave)
        for i, lag in enumerate((0.0, 0.4)):
            phase = (wave + lag) % 1.0
            radius = r * 0.25 + phase * (reach - r * 0.25)
            alpha = 0.26 * (1.0 - phase)
            self._blob_colors[i].rgba = (cr, cg, cb, alpha)
            self._blobs[i].pos = (cx - radius, cy - radius)
            self._blobs[i].size = (radius * 2, radius * 2)

            ring_r = r * 0.20 + phase * (reach - r * 0.20)
            ring_a = 0.38 * (1.0 - phase)
            if ring_a < 0.03:
                self._ring_colors[i].a = 0
            else:
                self._ring_colors[i].rgba = (cr, cg, cb, ring_a)
                self._rings[i].circle = (cx, cy, ring_r)
                self._rings[i].width = max(dp(1.5), r * 0.03)

        self._core_color.rgba = (cr, cg, cb, 1)
        self._core.pos = (cx - core, cy - core)
        self._core.size = (core * 2, core * 2)
