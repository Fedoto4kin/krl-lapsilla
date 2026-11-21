from kivy.animation import Animation
from kivy.metrics import dp
from kivy.properties import BooleanProperty, NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Ellipse, Line
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from widgets.ui_style import UIStyle


class MapNode(ButtonBehavior, FloatLayout):
    """Trail node: soft wash; invite = colour wave centre → rim."""

    invite = BooleanProperty(False)
    invite_wave = NumericProperty(0.0)

    def __init__(
        self,
        color: list,
        enabled: bool = True,
        radius: int = 50,
        icon: str | None = None,
        invite: bool = False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.node_color = color if enabled else [0.65, 0.65, 0.65, 1]
        self.enabled = enabled
        self.radius = radius
        self._invite_anim = None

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

        self.bind(
            pos=self._draw,
            size=self._draw,
            invite_wave=self._draw,
            invite=self._on_invite,
        )
        self.invite = invite

    @staticmethod
    def _smooth_texture(img, texture):
        if texture is None:
            return
        texture.mag_filter = "linear"
        texture.min_filter = "linear"

    def _stop_invite_anim(self):
        if self._invite_anim is not None:
            self._invite_anim.cancel(self)
            self._invite_anim = None

    def _on_invite(self, *_):
        self._stop_invite_anim()
        if self.invite:
            self.invite_wave = 0.0
            self._start_invite_cycle()
        else:
            self.invite_wave = 0.0
        self._draw()

    def _start_invite_cycle(self, *_):
        if not self.invite:
            return
        self._stop_invite_anim()
        self.invite_wave = 0.0
        # One-way 0→1 so rings travel centre → rim each cycle
        anim = Animation(invite_wave=1.0, duration=1.5)
        anim.bind(on_complete=self._on_invite_cycle_done)
        self._invite_anim = anim
        anim.start(self)

    def _on_invite_cycle_done(self, *_):
        self._invite_anim = None
        if self.invite and self.parent is not None:
            self._start_invite_cycle()

    def on_parent(self, *_):
        if self.parent is None:
            self._stop_invite_anim()

    def set_color(self, color: list):
        self.node_color = color
        self._draw()

    def _draw(self, *_):
        self.canvas.before.clear()
        self.canvas.after.clear()
        r = self.radius
        x, y = self.x, self.y
        cx, cy = x + r, y + r
        cr, cg, cb = self.node_color[:3]

        with self.canvas.before:
            # Soft watercolor wash under the icon (same as original)
            Color(cr, cg, cb, 0.18)
            Ellipse(pos=(x, y), size=(r * 2, r * 2))
            Color(cr, cg, cb, 0.10)
            mid = r * 0.78
            Ellipse(pos=(cx - mid, cy - mid), size=(mid * 2, mid * 2))
            if self.invite:
                # Wave under the icon (children draw above canvas.before)
                self._draw_color_wave(cx, cy, r, cr, cg, cb)
                self._draw_color_wave_rings(cx, cy, r, cr, cg, cb)

        with self.canvas.after:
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

    def _draw_color_wave(self, cx, cy, r, cr, cg, cb):
        """Filled colour blobs expanding from centre (under icon)."""
        wave = float(self.invite_wave)
        for lag in (0.0, 0.4):
            phase = (wave + lag) % 1.0
            radius = r * (0.25 + phase * 0.95)
            alpha = 0.62 * (1.0 - phase)
            Color(cr, cg, cb, alpha)
            Ellipse(
                pos=(cx - radius, cy - radius),
                size=(radius * 2, radius * 2),
            )

    def _draw_color_wave_rings(self, cx, cy, r, cr, cg, cb):
        """Coloured rings centre → rim (under icon; visible around pictogram)."""
        wave = float(self.invite_wave)
        for lag in (0.0, 0.4):
            phase = (wave + lag) % 1.0
            radius = r * (0.2 + phase * 0.92)
            alpha = 0.85 * (1.0 - phase)
            if alpha < 0.05:
                continue
            Color(cr, cg, cb, alpha)
            Line(circle=(cx, cy, radius), width=dp(3))
