"""Temporary frosted corner tools on the main menu (reset / demo).

Replace with a hidden gesture → admin panel for kiosk/release builds.
"""

from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivy.graphics import (
    Color,
    Line,
    RoundedRectangle,
    Rectangle,
    PushMatrix,
    PopMatrix,
    Rotate,
)
from kivy.core.image import Image as CoreImage
from kivy.uix.label import Label

from paths import asset_path
from widgets.ui_style import UIStyle

_SPIN_SEC = 0.45


class PilotToolButton(ButtonBehavior, Widget):
    """Small frosted square: optional doodle image or short label."""

    icon_angle = NumericProperty(0.0)

    def __init__(
        self,
        *,
        text="",
        image=None,
        on_press_cb=None,
        border=True,
        spin_on_press=False,
        **kwargs,
    ):
        kwargs.setdefault("size_hint", (None, None))
        super().__init__(**kwargs)
        self._on_press_cb = on_press_cb
        self._spin_on_press = spin_on_press
        self._spinning = False
        self._label = None
        self._tex = None
        self._border = None
        self._icon = None
        self._icon_rot = None
        if image:
            # No mipmap: small UI icons looked crunchy/pixelated with mip chains.
            self._tex = CoreImage(asset_path(image), mipmap=False).texture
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
            if self._tex is not None:
                PushMatrix()
                self._icon_rot = Rotate(angle=0, origin=(0, 0))
                Color(1, 1, 1, 1)
                self._icon = Rectangle(texture=self._tex)
                PopMatrix()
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
        self.bind(
            pos=self._sync,
            size=self._sync,
            icon_angle=self._apply_icon_transform,
        )
        self._sync()

    def _side(self):
        return UIStyle.fit(
            0.136,
            min_size=dp(75),
            max_size=dp(163),
            axis="min",
        )

    def _apply_pos_hint(self):
        """Keep corner anchors after size changes (FloatLayout can drop y)."""
        parent = self.parent
        if parent is None or parent.height <= 1 or parent.width <= 1:
            return
        ph = self.pos_hint or {}
        if "top" in ph:
            self.top = parent.height * float(ph["top"])
        elif "y" in ph:
            self.y = parent.height * float(ph["y"])
        if "right" in ph:
            self.right = parent.width * float(ph["right"])
        elif "x" in ph:
            self.x = parent.width * float(ph["x"])

    def _apply_icon_transform(self, *_):
        if self._icon is None or self._icon_rot is None:
            return
        ix, iy = self._icon.pos
        iw, ih = self._icon.size
        # Pivot = icon center in the same parent space as Rectangle.pos.
        self._icon_rot.origin = (ix + iw * 0.5, iy + ih * 0.5)
        # Negative = clockwise in Kivy/OpenGL.
        self._icon_rot.angle = float(self.icon_angle)

    def _sync(self, *_):
        side = self._side()
        self.size = (side, side)
        self._apply_pos_hint()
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
            self._apply_icon_transform()
        if self._label is not None:
            self._label.size = self.size
            self._label.pos = self.pos
            self._label.text_size = self.size

    def on_parent(self, *_):
        self._sync()

    def _spin_once(self, on_done=None):
        if self._icon is None:
            if on_done:
                on_done()
            return
        Animation.cancel_all(self, "icon_angle")
        self._spinning = True
        self.icon_angle = 0.0
        self._sync()

        def finished(*_):
            self.icon_angle = 0.0
            self._spinning = False
            if on_done:
                on_done()

        anim = Animation(icon_angle=-360.0, duration=_SPIN_SEC, t="out_cubic")
        anim.bind(on_complete=finished)
        anim.start(self)

    def on_release(self):
        if self._spinning:
            return
        if self._spin_on_press:
            self._spin_once()
        if self._on_press_cb:
            self._on_press_cb()
