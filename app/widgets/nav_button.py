from kivy.animation import Animation
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.properties import NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

from widgets.ui_style import UIStyle


class NavButton(ButtonBehavior, Widget):
    """Top-corner doodle+wash back/next. Pulse fades wash only; chevron stays."""

    wash_alpha = NumericProperty(1.0)

    # Shared pulse for Back and Next — soft ease, not a hard blink.
    _PULSE_LO = 0.42
    _PULSE_HI = 1.0
    _PULSE_HALF = 0.7
    _PULSE_T = "in_out_sine"

    def __init__(self, source: str, wash: str, edge: str = "left", **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        # pos_hint fights explicit corner layout — ignore if passed.
        kwargs.pop("pos_hint", None)
        super().__init__(**kwargs)
        if edge not in ("left", "right"):
            raise ValueError(f"edge must be 'left' or 'right', got {edge!r}")
        self.edge = edge
        self.source = source
        self._pulse = None
        self._texture = self._load_texture(source)
        wash_tex = self._load_texture(wash)
        with self.canvas.before:
            self._wash_color = Color(1, 1, 1, 1)
            self._wash = Rectangle(texture=wash_tex, pos=self.pos, size=self.size)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(texture=self._texture, pos=self.pos, size=self.size)
        self.bind(
            pos=self._sync_layers,
            size=self._sync_layers,
            wash_alpha=self._apply_wash,
            parent=self._on_parent,
        )

    @staticmethod
    def _load_texture(source: str):
        tex = CoreImage(source, mipmap=True).texture
        if tex is not None:
            # Same smoothing as MapNode icons — avoids nearest-neighbour jaggies.
            tex.mag_filter = "linear"
            tex.min_filter = "linear"
        return tex

    def _on_parent(self, *_):
        parent = self.parent
        if parent is None:
            return
        parent.bind(size=self._update, pos=self._update)
        self._update()

    def _sync_layers(self, *_):
        self._wash.pos = self.pos
        self._wash.size = self.size
        self._rect.pos = self.pos
        self._rect.size = self.size

    def _apply_wash(self, *_):
        self._wash_color.a = float(self.wash_alpha)

    def _update(self, *_):
        parent = self.parent
        if parent is None:
            return
        side = float(UIStyle.nav_side())
        self.size = (side, side)
        y = UIStyle.nav_y(parent.height)
        if self.edge == "left":
            x = UIStyle.nav_left_x(parent.width)
        else:
            x = UIStyle.nav_right_x(parent.width)
        # Parent is FloatLayout under Screen (local 0,0).
        self.pos = (float(x), float(y))
        self._sync_layers()

    def start_pulse(self):
        self.stop_pulse()
        self.opacity = 1
        self.wash_alpha = self._PULSE_HI
        half = {
            "duration": self._PULSE_HALF,
            "t": self._PULSE_T,
        }
        anim = (
            Animation(wash_alpha=self._PULSE_LO, **half)
            + Animation(wash_alpha=self._PULSE_HI, **half)
        )
        anim.repeat = True
        self._pulse = anim
        anim.start(self)

    def stop_pulse(self):
        if self._pulse is not None:
            self._pulse.cancel(self)
            self._pulse = None
        self.wash_alpha = self._PULSE_HI

    def collide_point(self, x, y):
        # Hidden/disabled Next must not eat touches (Widget.disabled absorbs).
        if self.disabled or self.opacity < 0.05:
            return False
        pad = float(UIStyle.nav_hit_pad())
        return (
            self.x - pad <= x <= self.x + self.width + pad
            and self.y - pad <= y <= self.y + self.height + pad
        )
