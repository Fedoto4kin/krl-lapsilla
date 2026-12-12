"""Circular «3+» age mark, sized by the intro attribution band."""

from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp, sp
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from widgets.ui_style import UIStyle


class AgeBadge(Widget):
    """Non-interactive disc. Caller sets the side; no screen-corner pos_hint."""

    def __init__(self, text: str = "3+", **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.pop("pos_hint", None)
        super().__init__(**kwargs)
        self._label = Label(
            text=text,
            bold=True,
            halign="center",
            valign="middle",
            color=(0.15, 0.15, 0.18, 1),
            size_hint=(None, None),
        )
        self.add_widget(self._label)
        with self.canvas.before:
            Color(1, 1, 1, 0.92)
            self._fill = Ellipse()
            Color(*UIStyle.BORDER_COLOR)
            self._rim = Line(circle=(0, 0, 1), width=dp(2))
        self.bind(pos=self._draw, size=self._draw)

    def set_side(self, side: float):
        side = float(side)
        self.size = (side, side)
        self._draw()

    def _draw(self, *_):
        side = float(self.width)
        if side <= 0:
            return
        self._fill.pos = self.pos
        self._fill.size = (side, side)
        cx = self.x + side * 0.5
        cy = self.y + side * 0.5
        self._rim.circle = (cx, cy, side * 0.46)
        self._rim.width = max(dp(1.5), side * 0.04)
        self._label.font_size = max(sp(14), side * 0.36)
        self._label.size = (side, side)
        self._label.pos = self.pos
        self._label.text_size = self._label.size

    def collide_point(self, x, y):
        return False
