from io import BytesIO

from kivy.animation import Animation
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from PIL import Image as PILImage

from widgets.lock_mark import lock_mark_texture
from widgets.ui_style import UIStyle
from widgets.yes_mark import YES_MARK_RGB, yes_mark_texture

_DISABLED_WASH = [0.65, 0.65, 0.65, 1]
# path -> {"color": texture, "gray": texture}
_ICON_TEXTURES: dict[str, dict[str, object]] = {}


def _icon_textures(path: str) -> dict[str, object]:
    """Colour and grayscale textures for a map-node doodle (cached)."""
    cached = _ICON_TEXTURES.get(path)
    if cached is not None:
        return cached
    sheet = PILImage.open(path).convert("RGBA")
    gray = sheet.convert("L").convert("RGBA")
    gray.putalpha(sheet.getchannel("A"))

    def _tex(img: PILImage.Image):
        buf = BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        texture = CoreImage(buf, ext="png").texture
        texture.mag_filter = "linear"
        texture.min_filter = "linear"
        return texture

    pair = {"color": _tex(sheet), "gray": _tex(gray)}
    _ICON_TEXTURES[path] = pair
    return pair


class MapNode(ButtonBehavior, FloatLayout):
    """Trail node: soft wash; invite = colour wave; done = green rim + yes.svg."""

    invite = BooleanProperty(False)
    invite_wave = NumericProperty(0.0)
    done = BooleanProperty(False)

    def __init__(
        self,
        color: list,
        enabled: bool = True,
        radius: int = 50,
        icon: str | None = None,
        invite: bool = False,
        done: bool = False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._theme_color = list(color)
        self.enabled = enabled
        self.disabled = not enabled
        self.node_color = list(color) if enabled else list(_DISABLED_WASH)
        self.radius = radius
        self._invite_anim = None
        self._gfx_ready = False
        self._icon = None
        self._icon_path = icon

        if icon:
            img = Image(
                fit_mode="contain",
                mipmap=False,
                size_hint=(0.83, 0.83),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
            )
            self._icon = img
            self.add_widget(img)
            self._apply_icon_texture()

        # ScrollView may move the touch outside the widget before up; still fire.
        self.always_release = True
        self._init_graphics()
        self.bind(
            pos=self._draw,
            size=self._draw,
            invite_wave=self._draw,
            invite=self._on_invite,
            done=self._draw,
        )
        self.invite = invite
        self.done = done

    def _apply_icon_texture(self):
        if self._icon is None or not self._icon_path:
            return
        pair = _icon_textures(self._icon_path)
        self._icon.texture = pair["color" if self.enabled else "gray"]

    def set_enabled(self, enabled: bool, color: list | None = None):
        """Toggle lock + grayscale icon; optional theme wash when unlocked."""
        if color is not None:
            self._theme_color = list(color)
        self.enabled = bool(enabled)
        self.disabled = not self.enabled
        self.node_color = (
            list(self._theme_color) if self.enabled else list(_DISABLED_WASH)
        )
        self._apply_icon_texture()
        if self._gfx_ready:
            self._draw()

    def _init_graphics(self):
        """Allocate canvas instructions once; _draw only updates them."""
        with self.canvas.before:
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

        with self.canvas.after:
            self._rim_color = Color(0.62, 0.62, 0.66, 0.95)
            self._rim = Line(circle=(0, 0, 1), width=1)
            # Black silhouette under the lock → ~1dp outline at any node size.
            self._lock_outline_color = Color(0, 0, 0, 0)
            self._lock_outline = Rectangle(
                texture=lock_mark_texture(),
                pos=(0, 0),
                size=(0, 0),
            )
            self._lock_color = Color(1, 1, 1, 0)
            self._lock = Rectangle(
                texture=lock_mark_texture(),
                pos=(0, 0),
                size=(0, 0),
            )
            self._check_color = Color(1, 1, 1, 0)
            self._check = Rectangle(
                texture=yes_mark_texture(),
                pos=(0, 0),
                size=(0, 0),
            )

        self._gfx_ready = True
        self._draw()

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
        self._theme_color = list(color)
        if self.enabled:
            self.node_color = list(color)
            self._draw()

    def _draw(self, *_):
        if not self._gfx_ready:
            return
        r = self.radius
        x, y = self.x, self.y
        cx, cy = x + r, y + r
        cr, cg, cb = self.node_color[:3]

        self._wash_color.rgba = (cr, cg, cb, 0.18)
        self._wash.pos = (x, y)
        self._wash.size = (r * 2, r * 2)

        mid = r * 0.78
        self._mid_color.rgba = (cr, cg, cb, 0.10)
        self._mid.pos = (cx - mid, cy - mid)
        self._mid.size = (mid * 2, mid * 2)

        wave = float(self.invite_wave) if self.invite else -1.0
        for i, lag in enumerate((0.0, 0.4)):
            if wave < 0:
                self._blob_colors[i].a = 0
                self._ring_colors[i].a = 0
                continue
            phase = (wave + lag) % 1.0
            radius = r * (0.25 + phase * 0.95)
            alpha = 0.62 * (1.0 - phase)
            self._blob_colors[i].rgba = (cr, cg, cb, alpha)
            self._blobs[i].pos = (cx - radius, cy - radius)
            self._blobs[i].size = (radius * 2, radius * 2)

            ring_r = r * (0.2 + phase * 0.92)
            ring_a = 0.85 * (1.0 - phase)
            if ring_a < 0.05:
                self._ring_colors[i].a = 0
            else:
                self._ring_colors[i].rgba = (cr, cg, cb, ring_a)
                self._rings[i].circle = (cx, cy, ring_r)
                self._rings[i].width = max(dp(2), r * 0.03)

        self._rim.circle = (cx, cy, r - dp(0.5))
        show_done = bool(self.done and self.enabled)
        if show_done:
            self._rim_color.rgba = (*YES_MARK_RGB, 1)
            self._rim.width = max(dp(2.5), r * 0.035)
        else:
            self._rim_color.rgba = (0.62, 0.62, 0.66, 0.95)
            self._rim.width = max(dp(1), r * 0.01)

        # Same lower-right badge spot for lock and done checkmark.
        bx, by, side = self._badge_anchor(cx, cy, r)

        if self.enabled:
            self._lock_outline_color.a = 0
            self._lock_outline.size = (0, 0)
            self._lock_color.a = 0
            self._lock.size = (0, 0)
        else:
            lock_side = UIStyle.lock_side(r)
            outline = lock_side + 2 * dp(1)
            self._lock_outline_color.a = 1
            self._lock_outline.pos = (bx - outline * 0.5, by - outline * 0.5)
            self._lock_outline.size = (outline, outline)
            self._lock_color.a = 1
            self._lock.pos = (bx - lock_side * 0.5, by - lock_side * 0.5)
            self._lock.size = (lock_side, lock_side)

        if show_done:
            self._check_color.a = 1
            self._check.pos = (bx - side * 0.5, by - side * 0.5)
            self._check.size = (side, side)
        else:
            self._check_color.a = 0
            self._check.size = (0, 0)

    @staticmethod
    def _badge_anchor(cx, cy, r):
        """Lower-right spot inside the disc. Returns (center_x, center_y, side)."""
        side = min(max(dp(12), r * 0.42), r * 0.85)
        half_diag = side * 0.70710678118
        reach = max(r - dp(1), side * 0.5)
        shift = max(0.0, reach - half_diag) * 0.70710678118
        return cx + shift, cy - shift, side
