from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage

from widgets.ui_style import UIStyle


class NavButton(ButtonBehavior, Widget):
    """Square doodle-style back/next control (top corners)."""

    def __init__(self, source: str, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        super().__init__(**kwargs)
        self.source = source
        self._texture = self._load_texture(source)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(texture=self._texture, pos=self.pos, size=self.size)
        self.bind(pos=self._update, size=self._update)

    @staticmethod
    def _load_texture(source: str):
        tex = CoreImage(source, mipmap=True).texture
        if tex is not None:
            # Same smoothing as MapNode icons — avoids nearest-neighbour jaggies.
            tex.mag_filter = "linear"
            tex.min_filter = "linear"
        return tex

    def _update(self, *_):
        # Tracks window like map nodes (UIStyle.fit); 512px assets stay sharp.
        side = UIStyle.nav_side()
        self.size = (side, side)
        self._rect.pos = self.pos
        self._rect.size = self.size

    def collide_point(self, x, y):
        # Hidden/disabled Next must not eat touches (Widget.disabled absorbs).
        if self.disabled or self.opacity < 0.05:
            return False
        return super().collide_point(x, y)
