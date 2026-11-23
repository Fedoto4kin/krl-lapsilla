"""Corner badge shown while scripted demo mode is active."""

from kivy.animation import Animation
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.core.image import Image as CoreImage

from paths import asset_path
from widgets.ui_style import UIStyle

# Warm yellow wash for the invite-style pulse.
_WASH = (0.95, 0.78, 0.22)
_HALO_SCALE = 1.7


class DemoBadge(Widget):
    """Robot on a white disc; invite-style pulse halo at 1.7× robot size."""

    invite_wave = NumericProperty(0.0)

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("pos_hint", {"right": 0.98, "y": 0.02})
        super().__init__(**kwargs)
        self._invite_anim = None
        self._gfx_ready = False
        source = asset_path("assets/images/ui/demo_robot.png")
        self._texture = CoreImage(source, mipmap=True).texture
        if self._texture is not None:
            self._texture.mag_filter = "linear"
            self._texture.min_filter = "linear"
        self._init_graphics()
        self.bind(pos=self._draw, size=self._draw, invite_wave=self._draw)
        self.opacity = 0
        self.disabled = True
        self._draw()

    def _init_graphics(self):
        with self.canvas.before:
            # Pulsing watercolor halo (1.7× robot).
            self._wash_color = Color(1, 1, 1, 0.18)
            self._wash = Ellipse()
            self._mid_color = Color(1, 1, 1, 0.10)
            self._mid = Ellipse()
            self._blob_colors = []
            self._blobs = []
            self._ring_colors = []
            self._rings = []
            for _ in range(2):
                self._blob_colors.append(Color(1, 1, 1, 0))
                self._blobs.append(Ellipse())
                self._ring_colors.append(Color(1, 1, 1, 0))
                self._rings.append(Line(circle=(0, 0, 1), width=1))
            # Solid white disc under the robot (current robot size).
            self._pad_color = Color(1, 1, 1, 0.75)
            self._pad = Ellipse()
        with self.canvas:
            Color(1, 1, 1, 1)
            self._icon = Rectangle(texture=self._texture)
        self._gfx_ready = True

    def _robot_side(self):
        return UIStyle.fit(
            0.09,
            min_size=dp(48),
            max_size=dp(110),
            axis="min",
        )

    def _draw(self, *_):
        if not self._gfx_ready:
            return
        robot = self._robot_side()
        halo = robot * _HALO_SCALE
        self.size = (halo, halo)
        cx = self.x + halo * 0.5
        cy = self.y + halo * 0.5
        halo_r = halo * 0.5
        robot_r = robot * 0.5
        cr, cg, cb = _WASH

        self._wash_color.rgba = (cr, cg, cb, 0.22)
        self._wash.pos = (self.x, self.y)
        self._wash.size = (halo, halo)

        mid = halo_r * 0.78
        self._mid_color.rgba = (cr, cg, cb, 0.12)
        self._mid.pos = (cx - mid, cy - mid)
        self._mid.size = (mid * 2, mid * 2)

        wave = float(self.invite_wave)
        for i, lag in enumerate((0.0, 0.4)):
            phase = (wave + lag) % 1.0
            radius = halo_r * (0.25 + phase * 0.95)
            alpha = 0.62 * (1.0 - phase)
            self._blob_colors[i].rgba = (cr, cg, cb, alpha)
            self._blobs[i].pos = (cx - radius, cy - radius)
            self._blobs[i].size = (radius * 2, radius * 2)

            ring_r = halo_r * (0.2 + phase * 0.92)
            ring_a = 0.85 * (1.0 - phase)
            if ring_a < 0.05:
                self._ring_colors[i].a = 0
            else:
                self._ring_colors[i].rgba = (cr, cg, cb, ring_a)
                self._rings[i].circle = (cx, cy, ring_r)
                self._rings[i].width = max(dp(2), halo_r * 0.03)

        self._pad_color.rgba = (1, 1, 1, 0.75)
        self._pad.pos = (cx - robot_r, cy - robot_r)
        self._pad.size = (robot, robot)

        pad = robot * 0.085
        icon = robot - 2 * pad
        self._icon.pos = (cx - icon * 0.5, cy - icon * 0.5)
        self._icon.size = (icon, icon)

    def _stop_invite_anim(self):
        if self._invite_anim is not None:
            self._invite_anim.cancel(self)
            self._invite_anim = None

    def _start_invite_cycle(self, *_):
        if self.opacity <= 0:
            return
        self._stop_invite_anim()
        self.invite_wave = 0.0
        anim = Animation(invite_wave=1.0, duration=1.5)
        anim.bind(on_complete=self._on_invite_cycle_done)
        self._invite_anim = anim
        anim.start(self)

    def _on_invite_cycle_done(self, *_):
        self._invite_anim = None
        if self.opacity > 0 and self.parent is not None:
            self._start_invite_cycle()

    def on_parent(self, *_):
        if self.parent is None:
            self._stop_invite_anim()

    def collide_point(self, x, y):
        # Visual-only overlay: never steal touches from the game.
        return False

    def show(self):
        self.opacity = 1
        self._draw()
        self._start_invite_cycle()

    def hide(self):
        self._stop_invite_anim()
        self.invite_wave = 0.0
        self.opacity = 0
