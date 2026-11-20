from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window
from kivy.metrics import dp


class NavButton(ButtonBehavior, Widget):
    """Square game-icons-style back/next control (top corners)."""

    def __init__(self, source: str, **kwargs):
        kwargs.setdefault('size_hint', (None, None))
        super().__init__(**kwargs)
        self.source = source
        self.bind(pos=self._update, size=self._update)

    def _update(self, *_):
        side = min(Window.width * 0.11, dp(96))
        self.size = (side, side)

        self.canvas.clear()
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(
                source=self.source,
                pos=self.pos,
                size=self.size,
            )
