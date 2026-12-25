"""Frosted theme card: big icon + small pair (bottom-right) + titles."""

import os

from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle

from paths import asset_path
from widgets.lock_mark import lock_mark_texture
from widgets.sketch import glow_from_ink, sketch_round_rect
from widgets.ui_style import UIStyle
from widgets.watercolor_text import WatercolorText
from widgets.yes_mark import yes_mark_texture


class _DoneMark(Widget):
    """yes.svg in the card corner. Touches fall through to the card."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(
                texture=yes_mark_texture(),
                pos=self.pos,
                size=self.size,
            )
        self.bind(pos=self._place, size=self._place)

    def collide_point(self, x, y):
        return False

    def _place(self, *_):
        # x/y/width/height, not .right/.top: those stay cached mid-layout.
        # Fit the square asset inside the slot and pin it to the top-left.
        width = float(self.width)
        height = float(self.height)
        tex = self._rect.texture
        tex_w = float(tex.width) if tex is not None else 1.0
        tex_h = float(tex.height) if tex is not None else 1.0
        aspect = tex_w / tex_h if tex_h else 1.0
        if height <= 0 or width <= 0:
            self._rect.size = (0, 0)
            return
        if width / height > aspect:
            draw_h = height
            draw_w = height * aspect
        else:
            draw_w = width
            draw_h = width / aspect
        self._rect.pos = (
            float(self.x),
            float(self.y) + height - draw_h,
        )
        self._rect.size = (draw_w, draw_h)


class _LockMark(Widget):
    """lock.svg in the card corner. Touches fall through to the card."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle(
                texture=lock_mark_texture(),
                pos=self.pos,
                size=self.size,
            )
        self.bind(pos=self._place, size=self._place)

    def collide_point(self, x, y):
        return False

    def _place(self, *_):
        side = min(float(self.width), float(self.height))
        self._rect.size = (side, side)
        self._rect.pos = (
            float(self.x) + (float(self.width) - side) * 0.5,
            float(self.y) + (float(self.height) - side) * 0.5,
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
    done = BooleanProperty(False)
    locked = BooleanProperty(False)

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
            pos_hint={"center_x": 0.401, "center_y": 0.58},
        )
        self._small = Image(
            allow_stretch=True,
            keep_ratio=True,
            size_hint=(0.28, 0.28),
            pos_hint={"right": 0.86, "y": 0.33},
        )
        self.add_widget(self._big)
        self.add_widget(self._small)

        ink = list(self.ink)
        if len(ink) == 3:
            ink.append(1)
        glow = glow_from_ink(ink)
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

        title_fs = UIStyle.menu_title_font()
        sub_fs = UIStyle.menu_subtitle_font()
        self._title = WatercolorText(
            text=self.title,
            font_size=title_fs,
            fill=ink,
            glow=glow,
            bold=True,
            size_hint=(0.9, None),
            height=title_fs * 1.25,
            pos_hint={"center_x": 0.5, "y": 0.12},
        )
        self._subtitle = WatercolorText(
            text=self.subtitle,
            font_size=sub_fs,
            fill=sub_fill,
            glow=sub_glow,
            bold=False,
            italic=True,
            size_hint=(0.9, None),
            height=sub_fs * 1.2,
            pos_hint={"center_x": 0.5, "y": 0.04},
        )
        self.add_widget(self._title)
        self.add_widget(self._subtitle)
        # Same layer as the animal/object icons: FloatLayout owns the corner.
        self._mark = _DoneMark(
            size_hint=(0.11 * 1.7, 0.09 * 1.7),
            pos_hint={"x": 0.08, "top": 0.92},
            opacity=0,
        )
        self.add_widget(self._mark)
        self._lock = _LockMark(
            size_hint=(0.16, 0.14),
            pos_hint={"center_x": 0.5, "center_y": 0.58},
            opacity=0,
        )
        self.add_widget(self._lock)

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
            done=self._update_graphics,
            locked=self._on_locked,
            state=self._on_state,
        )
        self._on_icon_big()
        self._on_icon_small()
        self._on_focused()
        self._on_card_opacity()
        self._on_locked()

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
        glow = glow_from_ink(ink)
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

    def _icon_rgba(self):
        if self.locked:
            return (0.55, 0.55, 0.55, 1)
        return (1, 1, 1, 1)

    def _on_icon_big(self, *_):
        path = _image_path(self.icon_big)
        self._big.source = path if path and os.path.isfile(path) else ""
        self._big.opacity = 1 if self._big.source else 0
        self._big.color = self._icon_rgba()

    def _on_icon_small(self, *_):
        path = _image_path(self.icon_small)
        self._small.source = path if path and os.path.isfile(path) else ""
        self._small.opacity = 1 if self._small.source else 0
        self._small.color = self._icon_rgba()

    def _on_locked(self, *_):
        self._on_icon_big()
        self._on_icon_small()
        self._update_graphics()

    def _on_focused(self, *_):
        show_text = 1.0 if self.focused else 0.0
        self._title.opacity = show_text
        self._subtitle.opacity = show_text
        self._sync_fonts()

    def _sync_fonts(self, *_):
        title_fs = UIStyle.menu_title_font()
        sub_fs = UIStyle.menu_subtitle_font()
        self._set_wc_font(self._title, title_fs)
        self._title.height = title_fs * 1.25
        self._set_wc_font(self._subtitle, sub_fs)
        self._subtitle.height = sub_fs * 1.2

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
        self._sync_fonts()
        shadow = dp(2) if self._pressed and self.focused else dp(5)
        self.shadow_rect.pos = (self.x + shadow * 0.25, self.y - shadow)
        self.shadow_rect.size = self.size
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

        pad = UIStyle.BORDER_WIDTH * 0.5
        self.border_line.points = sketch_round_rect(
            self.x + pad,
            self.y + pad,
            max(self.width - pad * 2, 1),
            max(self.height - pad * 2, 1),
            UIStyle.RADIUS,
            wobble=dp(1.6),
            step=dp(12),
        )
        self._mark.opacity = 1 if self.done and not self.locked else 0
        self._lock.opacity = 1 if self.locked else 0
