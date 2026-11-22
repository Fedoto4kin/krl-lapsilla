"""Frosted theme card: big icon + small pair (bottom-right) + titles."""

import math
import os

from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.graphics import Color, Line, RoundedRectangle

from paths import asset_path
from widgets.ui_style import UIStyle
from widgets.watercolor_text import WatercolorText


def _sketch_round_rect(x, y, w, h, r, wobble=2.2, step=10):
    """Polyline approximating a rounded rect with hand-drawn wobble."""
    r = min(r, w * 0.5, h * 0.5)
    pts = []

    def emit(px, py, t):
        jx = math.sin(t * 1.7 + px * 0.03) * wobble
        jy = math.cos(t * 1.3 + py * 0.03) * wobble
        pts.extend([px + jx, py + jy])

    t = 0.0
    x0, x1 = x + r, x + w - r
    n = max(int((x1 - x0) / step), 2)
    for i in range(n + 1):
        emit(x0 + (x1 - x0) * i / n, y, t)
        t += 0.35
    for i in range(1, 7):
        a = -math.pi / 2 + (math.pi / 2) * i / 6
        emit(x + w - r + math.cos(a) * r, y + r + math.sin(a) * r, t)
        t += 0.4
    y0, y1 = y + r, y + h - r
    n = max(int((y1 - y0) / step), 2)
    for i in range(1, n + 1):
        emit(x + w, y0 + (y1 - y0) * i / n, t)
        t += 0.35
    for i in range(1, 7):
        a = 0 + (math.pi / 2) * i / 6
        emit(x + w - r + math.cos(a) * r, y + h - r + math.sin(a) * r, t)
        t += 0.4
    n = max(int((x1 - x0) / step), 2)
    for i in range(1, n + 1):
        emit(x1 - (x1 - x0) * i / n, y + h, t)
        t += 0.35
    for i in range(1, 7):
        a = math.pi / 2 + (math.pi / 2) * i / 6
        emit(x + r + math.cos(a) * r, y + h - r + math.sin(a) * r, t)
        t += 0.4
    n = max(int((y1 - y0) / step), 2)
    for i in range(1, n + 1):
        emit(x, y1 - (y1 - y0) * i / n, t)
        t += 0.35
    for i in range(1, 7):
        a = math.pi + (math.pi / 2) * i / 6
        emit(x + r + math.cos(a) * r, y + r + math.sin(a) * r, t)
        t += 0.4
    return pts


def _glow_from_ink(ink):
    r, g, b = ink[0], ink[1], ink[2]
    return (
        min(r * 0.75 + 0.2, 1),
        min(g * 0.75 + 0.2, 1),
        min(b * 0.75 + 0.2, 1),
        1,
    )


def _image_path(rel: str) -> str:
    if not rel:
        return ""
    if rel.startswith("assets/"):
        return asset_path(rel)
    return asset_path(os.path.join("assets", "images", rel))


class ThemeCard(ButtonBehavior, FloatLayout):
    """Frosted card showing a theme pair (big + small) and titles."""

    focused = BooleanProperty(True)
    title = StringProperty("")
    subtitle = StringProperty("")
    ink = ListProperty([0.12, 0.52, 0.48, 1])
    icon_big = StringProperty("")
    icon_small = StringProperty("")
    card_opacity = NumericProperty(1.0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Screen (RelativeLayout) delivers grab up in window coords; collide
        # against local pos then fails in windowed layouts — still fire click.
        self.always_release = True
        self._pressed = False
        self._item = None
        self.slot_offset = 0

        with self.canvas.before:
            self.shadow_color = Color(0.12, 0.16, 0.14, 0.16)
            self.shadow_rect = RoundedRectangle(radius=[UIStyle.RADIUS])
            self.bg_color_instr = Color(*UIStyle.BUTTON_BG)
            self.bg_rect = RoundedRectangle(radius=[UIStyle.RADIUS])
            self.border_color_instr = Color(*UIStyle.BORDER_COLOR)
            self.border_line = Line(
                points=[],
                width=UIStyle.BORDER_WIDTH,
                cap="round",
                joint="round",
                close=True,
            )

        self._big = Image(
            allow_stretch=True,
            keep_ratio=True,
            size_hint=(0.62, 0.55),
            pos_hint={"center_x": 0.42, "center_y": 0.58},
        )
        self._small = Image(
            allow_stretch=True,
            keep_ratio=True,
            size_hint=(0.28, 0.28),
            pos_hint={"right": 0.94, "y": 0.28},
        )
        self.add_widget(self._big)
        self.add_widget(self._small)

        ink = list(self.ink)
        if len(ink) == 3:
            ink.append(1)
        glow = _glow_from_ink(ink)
        sub_glow = (
            min(glow[0] * 0.85 + 0.1, 1),
            min(glow[1] * 0.85 + 0.1, 1),
            min(glow[2] * 0.85 + 0.1, 1),
            0.85,
        )
        sub_fill = (
            min(ink[0] * 0.75 + 0.08, 0.55),
            min(ink[1] * 0.75 + 0.08, 0.55),
            min(ink[2] * 0.75 + 0.08, 0.55),
            1,
        )

        self._title = WatercolorText(
            text=self.title,
            font_size=UIStyle.FONT_LG,
            fill=ink,
            glow=glow,
            bold=True,
            size_hint=(0.9, None),
            height=UIStyle.FONT_LG * 1.25,
            pos_hint={"center_x": 0.5, "y": 0.12},
        )
        self._subtitle = WatercolorText(
            text=self.subtitle,
            font_size=UIStyle.FONT_SM,
            fill=sub_fill,
            glow=sub_glow,
            bold=False,
            italic=True,
            size_hint=(0.9, None),
            height=UIStyle.FONT_SM * 1.2,
            pos_hint={"center_x": 0.5, "y": 0.04},
        )
        self.add_widget(self._title)
        self.add_widget(self._subtitle)

        self.bind(
            pos=self._update_graphics,
            size=self._update_graphics,
            card_opacity=self._on_card_opacity,
            focused=self._on_focused,
            title=self._sync_title,
            subtitle=self._sync_subtitle,
            ink=self._sync_ink,
            icon_big=self._on_icon_big,
            icon_small=self._on_icon_small,
            state=self._on_state,
        )
        self._on_icon_big()
        self._on_icon_small()
        self._on_focused()
        self._on_card_opacity()

    def set_item(self, item: dict | None):
        self._item = item or {}
        self.title = self._item.get("title") or self._item.get("text", "")
        self.subtitle = self._item.get("subtitle", "")
        ink = self._item.get("ink")
        if ink:
            self.ink = list(ink)
        self.icon_big = self._item.get("icon_big", "")
        self.icon_small = self._item.get("icon_small", "")

    def _set_wc_text(self, widget, text):
        for lab in widget._labels:
            lab.text = text

    def _set_wc_font(self, widget, font_size):
        for lab in widget._labels:
            lab.font_size = font_size

    def _set_wc_colors(self, widget, fill, glow):
        # glow layers first, fill last (see WatercolorText)
        layers = widget._labels
        if len(layers) < 3:
            return
        r, g, b = glow[0], glow[1], glow[2]
        layers[0].color = (r, g, b, 0.12)
        layers[0].outline_color = (r, g, b, 0.28)
        layers[1].color = (r, g, b, 0.18)
        layers[1].outline_color = (r, g, b, 0.40)
        layers[2].color = fill

    def _sync_title(self, *_):
        self._set_wc_text(self._title, self.title)

    def _sync_subtitle(self, *_):
        self._set_wc_text(self._subtitle, self.subtitle)

    def _sync_ink(self, *_):
        ink = list(self.ink)
        if len(ink) == 3:
            ink.append(1)
        glow = _glow_from_ink(ink)
        sub_glow = (
            min(glow[0] * 0.85 + 0.1, 1),
            min(glow[1] * 0.85 + 0.1, 1),
            min(glow[2] * 0.85 + 0.1, 1),
            0.85,
        )
        sub_fill = (
            min(ink[0] * 0.75 + 0.08, 0.55),
            min(ink[1] * 0.75 + 0.08, 0.55),
            min(ink[2] * 0.75 + 0.08, 0.55),
            1,
        )
        self._set_wc_colors(self._title, ink, glow)
        self._set_wc_colors(self._subtitle, sub_fill, sub_glow)

    def _on_icon_big(self, *_):
        path = _image_path(self.icon_big)
        self._big.source = path if path and os.path.isfile(path) else ""
        self._big.opacity = 1 if self._big.source else 0

    def _on_icon_small(self, *_):
        path = _image_path(self.icon_small)
        self._small.source = path if path and os.path.isfile(path) else ""
        self._small.opacity = 1 if self._small.source else 0

    def _on_focused(self, *_):
        show_text = 1.0 if self.focused else 0.0
        self._title.opacity = show_text
        self._subtitle.opacity = show_text
        font = UIStyle.FONT_XL if self.focused else UIStyle.FONT_LG
        self._set_wc_font(self._title, font)
        self._title.height = font * 1.25

    def _on_card_opacity(self, *_):
        self.opacity = self.card_opacity

    def _on_state(self, *_):
        self._pressed = self.state == "down"
        if self._pressed and self.focused:
            self.bg_color_instr.rgba = UIStyle.BUTTON_BG_DOWN
            self.border_color_instr.rgba = UIStyle.BORDER_COLOR_DOWN
        else:
            self.bg_color_instr.rgba = UIStyle.BUTTON_BG
            self.border_color_instr.rgba = UIStyle.BORDER_COLOR
        self._update_graphics()

    def _update_graphics(self, *_):
        shadow = dp(2) if self._pressed and self.focused else dp(5)
        self.shadow_rect.pos = (self.x + shadow * 0.25, self.y - shadow)
        self.shadow_rect.size = self.size
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

        pad = UIStyle.BORDER_WIDTH * 0.5
        self.border_line.points = _sketch_round_rect(
            self.x + pad,
            self.y + pad,
            max(self.width - pad * 2, 1),
            max(self.height - pad * 2, 1),
            UIStyle.RADIUS,
            wobble=dp(1.6),
            step=dp(12),
        )
