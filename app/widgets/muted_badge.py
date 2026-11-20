"""Dev/debug badge for cards that have no audio file."""

from kivy.metrics import dp, sp
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle


class MutedBadge(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("text", "muted")
        kwargs.setdefault("font_size", sp(12))
        kwargs.setdefault("bold", True)
        kwargs.setdefault("color", (0.35, 0.35, 0.35, 1))
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.size = (dp(52), dp(20))
        with self.canvas.before:
            Color(0.85, 0.85, 0.85, 0.92)
            self._bg = RoundedRectangle(radius=[dp(4)])
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self.text_size = self.size
