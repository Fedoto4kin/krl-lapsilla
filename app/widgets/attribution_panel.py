"""Kiosk intro attributions: frosted band with text, QR, and age badge."""

from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from paths import asset_path
from runtime_settings import map_margin_left
from services.attributions import (
    AGE_BADGE,
    COURSE_QR_ASSET,
    attribution_lines,
)
from widgets.age_badge import AgeBadge
from widgets.sketch import sketch_round_rect
from widgets.ui_style import UIStyle

_TEAL = (0.12, 0.52, 0.48, 1)
_INK = (0.22, 0.22, 0.24, 1)


def band_height() -> float:
    """Высота информационной рамки на приветствии."""
    return float(
        UIStyle.fit(
            0.18,
            min_size=dp(110),
            max_size=dp(170),
            axis="height",
        )
    )


def band_top() -> float:
    """Верх рамки в координатах экрана."""
    return float(UIStyle.PADDING_MD) + band_height()


class AttributionPanel(BoxLayout):
    """Bottom frosted card; does not steal the tap-to-enter gesture."""

    def __init__(self, **kwargs):
        kwargs.setdefault("orientation", "horizontal")
        kwargs.setdefault("size_hint", (None, None))
        kwargs.pop("pos_hint", None)
        super().__init__(**kwargs)
        self.spacing = dp(16)

        with self.canvas.before:
            self._bg_color = Color(*UIStyle.BUTTON_BG)
            self._bg = RoundedRectangle(radius=[UIStyle.RADIUS])
            self._rim_color = Color(*UIStyle.BORDER_COLOR)
            self._rim = Line(
                width=float(UIStyle.BORDER_WIDTH),
                cap="round",
                joint="round",
                close=True,
            )
        self.bind(pos=self._sync_chrome, size=self._sync_chrome)

        self._text_col = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            spacing=dp(4),
        )
        self._text_wrap = AnchorLayout(
            anchor_x="left",
            anchor_y="center",
            size_hint=(1, 1),
        )
        self._text_wrap.add_widget(self._text_col)
        self._labels: list[Label] = []
        for line in attribution_lines():
            self._labels.append(self._line(line, _INK))

        self._qr = Image(
            source=asset_path(COURSE_QR_ASSET),
            size_hint=(None, None),
            fit_mode="contain",
        )
        self._qr_wrap = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(None, 1),
        )
        self._qr_wrap.add_widget(self._qr)

        self._badge = AgeBadge(text=AGE_BADGE)
        self._badge_wrap = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(None, 1),
        )
        self._badge_wrap.add_widget(self._badge)

        self.add_widget(self._text_wrap)
        self.add_widget(self._qr_wrap)
        self.add_widget(self._badge_wrap)

    def _line(self, text: str, color) -> Label:
        lab = Label(
            text=text,
            color=color,
            halign="left",
            valign="middle",
            size_hint=(1, None),
            shorten=False,
        )
        lab.bind(
            width=self._reflow_label,
            texture_size=self._on_label_texture,
        )
        self._text_col.add_widget(lab)
        return lab

    def _reflow_label(self, lab, width):
        lab.text_size = (width, None)

    def _on_label_texture(self, lab, size):
        lab.height = max(sp(16), size[1])

    def on_parent(self, *_):
        parent = self.parent
        if parent is None:
            return
        parent.bind(size=self._fit, pos=self._fit)
        self._fit()

    def _panel_height(self) -> float:
        return band_height()

    def _font(self) -> float:
        return float(
            UIStyle.fit(
                0.018,
                min_size=sp(14),
                max_size=sp(20),
                axis="height",
            )
        )

    def _fit(self, *_):
        parent = self.parent
        if parent is None:
            return
        height = self._panel_height()
        margin = float(UIStyle.PADDING_MD)
        left = float(map_margin_left()) + margin
        self.size_hint = (None, None)
        self.height = height
        self.y = margin
        self.x = left
        self.width = max(0.0, float(parent.width) - left - margin)
        pad = margin * 0.6
        self.padding = (pad, pad * 0.7, pad, pad * 0.7)

        side = max(dp(56), height - pad * 2)
        self._qr.size = (side, side)
        self._qr_wrap.width = side
        badge_side = side * 0.72
        self._badge.set_side(badge_side)
        self._badge_wrap.width = badge_side + dp(4)

        font = self._font()
        for lab in self._labels:
            lab.font_size = font
            lab.text_size = (max(lab.width, 1), None)
            lab.height = font * 1.35
        self._text_col.height = (
            len(self._labels) * font * 1.35
            + self._text_col.spacing * max(len(self._labels) - 1, 0)
        )
        self._sync_chrome()

    def _sync_chrome(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._bg.radius = [float(UIStyle.RADIUS)]
        if self.width <= 0 or self.height <= 0:
            self._rim.points = []
            return
        self._rim.points = sketch_round_rect(
            self.x,
            self.y,
            self.width,
            self.height,
            float(UIStyle.RADIUS),
        )
        self._rim.width = float(UIStyle.BORDER_WIDTH)

    def collide_point(self, x, y):
        return False
