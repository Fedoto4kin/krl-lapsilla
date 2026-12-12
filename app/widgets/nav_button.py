from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage

from widgets.ui_style import UIStyle


class NavButton(ButtonBehavior, Widget):
    """Mid-side doodle+wash back/next control (left or right gutter)."""

    def __init__(self, source: str, edge: str = "left", **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        # pos_hint fights explicit mid-side layout — ignore if passed.
        kwargs.pop("pos_hint", None)
        super().__init__(**kwargs)
        if edge not in ("left", "right"):
            raise ValueError(f"edge must be 'left' or 'right', got {edge!r}")
        self.edge = edge
        self.source = source
        self._texture = self._load_texture(source)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(texture=self._texture, pos=self.pos, size=self.size)
        self.bind(pos=self._sync_rect, size=self._sync_rect)
        self.bind(parent=self._on_parent)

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

    def _sync_rect(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size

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
        self._sync_rect()

    def collide_point(self, x, y):
        # Hidden/disabled Next must not eat touches (Widget.disabled absorbs).
        if self.disabled or self.opacity < 0.05:
            return False
        pad = float(UIStyle.nav_hit_pad())
        return (
            self.x - pad <= x <= self.x + self.width + pad
            and self.y - pad <= y <= self.y + self.height + pad
        )
