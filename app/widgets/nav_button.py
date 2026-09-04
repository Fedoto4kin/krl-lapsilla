from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.core.window import Window


BACK_RATIO = 151 / 299


class NavButton(ButtonBehavior, Widget):
    def __init__(self, source: str, **kwargs):
        kwargs.setdefault('size_hint', (None, None))
        super().__init__(**kwargs)
        self.source = source
        self.bind(pos=self._update, size=self._update)

    def _update(self, *_):
        w = Window.width * 0.18
        h = w * BACK_RATIO
        self.size = (w, h)

        self.canvas.clear()
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(
                source=self.source,
                pos=self.pos,
                size=self.size,
            )