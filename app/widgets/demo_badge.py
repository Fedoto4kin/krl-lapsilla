"""Corner badge shown while scripted demo mode is active."""

from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage

from paths import asset_path
from widgets.ui_style import UIStyle


class DemoBadge(Widget):
    """Friendly robot doodle in the bottom-right corner (demo attract mode)."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("pos_hint", {"right": 0.98, "y": 0.02})
        super().__init__(**kwargs)
        source = asset_path("assets/images/ui/demo_robot.png")
        self._texture = CoreImage(source, mipmap=True).texture
        if self._texture is not None:
            self._texture.mag_filter = "linear"
            self._texture.min_filter = "linear"
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(texture=self._texture, pos=self.pos, size=self.size)
        self.bind(pos=self._update, size=self._update)
        self.opacity = 0
        self.disabled = True
        self._update()

    def _update(self, *_):
        side = UIStyle.fit(
            0.09,
            min_size=dp(48),
            max_size=dp(110),
            axis="min",
        )
        self.size = (side, side)
        self._rect.pos = self.pos
        self._rect.size = self.size

    def collide_point(self, x, y):
        # Visual-only overlay: never steal touches from the game.
        return False

    def show(self):
        self.opacity = 1
        self._update()

    def hide(self):
        self.opacity = 0
