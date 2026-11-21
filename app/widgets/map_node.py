from kivy.metrics import dp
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
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.node_color = color if enabled else [0.65, 0.65, 0.65, 1]
        self.enabled = enabled
        self.radius = radius

        if icon:
            img = Image(
                source=icon,
                fit_mode="contain",
                mipmap=False,
                size_hint=(0.83, 0.83),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
            )
            img.bind(texture=self._smooth_texture)
            self.add_widget(img)
            self._smooth_texture(img, img.texture)

        self.bind(pos=self._draw, size=self._draw)

    @staticmethod
    def _smooth_texture(img, texture):
        if texture is None:
            return
        texture.mag_filter = "linear"
        texture.min_filter = "linear"

    def _draw(self, *_):
        self.canvas.before.clear()
        self.canvas.after.clear()
        r = self.radius
        x, y = self.x, self.y
        cx, cy = x + r, y + r
        cr, cg, cb = self.node_color[:3]

        with self.canvas.before:
            # Soft watercolor wash under the icon
            Color(cr, cg, cb, 0.18)
            Ellipse(pos=(x, y), size=(r * 2, r * 2))
            Color(cr, cg, cb, 0.10)
            mid = r * 0.78
            Ellipse(pos=(cx - mid, cy - mid), size=(mid * 2, mid * 2))

        with self.canvas.after:
            # Rim drawn AFTER the icon so outlines never get covered/broken.
            Color(0.62, 0.62, 0.66, 0.95)
            Line(circle=(cx, cy, r - dp(0.5)), width=dp(1))

            if not self.enabled:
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
