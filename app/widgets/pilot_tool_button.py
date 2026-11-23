"""Temporary frosted corner tools on the main menu (reset / demo).

Replace with a hidden gesture → admin panel for kiosk/release builds.
"""

from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivy.graphics import Color, Line, RoundedRectangle, Rectangle
from kivy.core.image import Image as CoreImage
from kivy.uix.label import Label

from paths import asset_path
from widgets.ui_style import UIStyle


class PilotToolButton(ButtonBehavior, Widget):
    """Small frosted square: optional doodle image or short label."""

    def __init__(self, *, text="", image=None, on_press_cb=None, border=True, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        super().__init__(**kwargs)
        self._on_press_cb = on_press_cb
        self._label = None
        self._tex = None
        self._border = None
        if image:
            self._tex = CoreImage(asset_path(image), mipmap=True).texture
            if self._tex is not None:
                self._tex.mag_filter = "linear"
                self._tex.min_filter = "linear"
        with self.canvas.before:
            Color(*UIStyle.BUTTON_BG)
            self._bg = RoundedRectangle(radius=[dp(12)])
            if border:
                Color(*UIStyle.BORDER_COLOR)
                self._border = Line(width=1.8)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._icon = Rectangle(texture=self._tex) if self._tex else None
        if text and not image:
            self._label = Label(
                text=text,
                font_size=sp(22),
                bold=True,
                color=UIStyle.BORDER_COLOR,
                size_hint=(None, None),
                halign="center",
                valign="middle",
            )
            self.add_widget(self._label)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _side(self):
        return UIStyle.fit(
            0.136,
            min_size=dp(75),
            max_size=dp(163),
            axis="min",
        )

    def _sync(self, *_):
        side = self._side()
        self.size = (side, side)
        self._bg.pos = self.pos
        self._bg.size = self.size
        if self._border is not None:
            r = dp(12)
            self._border.rounded_rectangle = (
                self.x,
                self.y,
                self.width,
                self.height,
                r,
                r,
                r,
                r,
            )
        # ~12% from button edge to icon artwork (PNGs are tight-cropped).
        inner = side * 0.12
        if self._icon is not None:
            self._icon.pos = (self.x + inner, self.y + inner)
            self._icon.size = (side - 2 * inner, side - 2 * inner)
        if self._label is not None:
            self._label.size = self.size
            self._label.pos = self.pos
            self._label.text_size = self.size

    def on_release(self):
        if self._on_press_cb:
            self._on_press_cb()
