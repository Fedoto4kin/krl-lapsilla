from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Ellipse, Line
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from widgets.ui_style import UIStyle


class MapNode(ButtonBehavior, FloatLayout):
    def __init__(
        self,
        color: list,
        enabled: bool = True,
        radius: int = 50,
        icon: str | None = None,
        label: str = "",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.node_color = color if enabled else [0.7, 0.7, 0.7, 1]
        self.node_color_inner = [min(c + 0.15, 1) for c in self.node_color[:3]] + [1]
        self.enabled = enabled
        self.radius = radius

        if icon:
            self.add_widget(
                Image(
                    source=icon,
                    allow_stretch=True,
                    keep_ratio=True,
                    size_hint=(0.72, 0.72),
                    pos_hint={"center_x": 0.5, "center_y": 0.5},
                )
            )

        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        r = self.radius
        x, y = self.x, self.y

        with self.canvas.before:
            Color(*self.node_color)
            Ellipse(pos=(x, y), size=(r * 2, r * 2))

            Color(*self.node_color_inner)
            inner = r * 0.88
            offset = r - inner
            Ellipse(pos=(x + offset, y + offset), size=(inner * 2, inner * 2))

            if not self.enabled:
                cx = x + r
                cy = y + r
                Color(0.55, 0.55, 0.55, 1)
                Line(
                    rounded_rectangle=(
                        cx - UIStyle.LOCK_W / 2,
                        cy - UIStyle.LOCK_H / 2,
                        UIStyle.LOCK_W,
                        UIStyle.LOCK_H,
                        UIStyle.LOCK_RADIUS
                    ),
                    width=UIStyle.BORDER_WIDTH
                )
                Line(
                    points=[
                        cx - UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2,
                        cx - UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2 + UIStyle.LOCK_ARCH_H,
                        cx + UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2 + UIStyle.LOCK_ARCH_H,
                        cx + UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2,
                    ],
                    width=UIStyle.BORDER_WIDTH
                )
