from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Ellipse, Line
from kivy.uix.behaviors import ButtonBehavior
from widgets.svg_icon import SvgIcon
from widgets.ui_style import UIStyle


class MapNode(ButtonBehavior, FloatLayout):
    def __init__(
        self,
        color: list,
        enabled: bool = True,
        radius: int = 50,
        icon: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.node_color = color if enabled else [0.7, 0.7, 0.7, 1]
        self.enabled = enabled
        self.radius = radius

        if icon:
            # Colored thick outline on white disc (Saltlight-like).
            self.add_widget(
                SvgIcon(
                    source=icon,
                    tint=self.node_color,
                    size_hint=(0.62, 0.62),
                    pos_hint={"center_x": 0.5, "center_y": 0.5},
                )
            )

        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        self.canvas.after.clear()
        r = self.radius
        x, y = self.x, self.y

        with self.canvas.before:
            # Colored rim
            Color(*self.node_color)
            Ellipse(pos=(x, y), size=(r * 2, r * 2))

            # White disc for pictogram contrast
            Color(1, 1, 1, 1)
            white = r * 0.78
            wo = r - white
            Ellipse(pos=(x + wo, y + wo), size=(white * 2, white * 2))

        if not self.enabled:
            cx = x + r
            cy = y + r
            with self.canvas.after:
                Color(0.55, 0.55, 0.55, 1)
                Line(
                    rounded_rectangle=(
                        cx - UIStyle.LOCK_W / 2,
                        cy - UIStyle.LOCK_H / 2,
                        UIStyle.LOCK_W,
                        UIStyle.LOCK_H,
                        UIStyle.LOCK_RADIUS,
                    ),
                    width=UIStyle.BORDER_WIDTH,
                )
                Line(
                    points=[
                        cx - UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2,
                        cx - UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2 + UIStyle.LOCK_ARCH_H,
                        cx + UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2 + UIStyle.LOCK_ARCH_H,
                        cx + UIStyle.LOCK_ARCH_W, cy + UIStyle.LOCK_H / 2,
                    ],
                    width=UIStyle.BORDER_WIDTH,
                )
