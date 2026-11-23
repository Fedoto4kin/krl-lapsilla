from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line

from widgets.hover_behavior import HoverBehavior
from widgets.sketch import glow_from_ink, sketch_round_rect
from widgets.ui_style import UIStyle
from widgets.watercolor_text import WatercolorText


class MenuButton(HoverBehavior, ButtonBehavior, BoxLayout):
    """Frosted card + ink border; white letters with soft watercolor glow."""

    def __init__(self, title="", subtitle="", ink=None, font_size=None, **kwargs):
        kwargs.pop("color", None)
        kwargs.pop("text", None)
        font_size = font_size if font_size is not None else UIStyle.FONT_XL
        ink = list(ink) if ink else list(UIStyle.MENU_INK_COLORS[0])
        if len(ink) == 3:
            ink.append(1)
        glow = glow_from_ink(ink)
        # Slightly deeper glow for subtitle
        sub_glow = (
            min(glow[0] * 0.85 + 0.1, 1),
            min(glow[1] * 0.85 + 0.1, 1),
            min(glow[2] * 0.85 + 0.1, 1),
            0.85,
        )

        super().__init__(
            orientation="vertical",
            padding=(dp(16), dp(10)),
            spacing=dp(0),
            **kwargs
        )
        self._pressed = False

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

        # Crisp ink letters + soft pastel bloom (readable on frosted cards).
        # Fixed line heights + spacers: title/subtitle sit close, pair centered.
        self._title = WatercolorText(
            text=title,
            font_size=font_size,
            fill=ink,
            glow=glow,
            bold=True,
            size_hint=(1, None),
            height=font_size * 1.25,
        )
        sub_fill = (
            min(ink[0] * 0.75 + 0.08, 0.55),
            min(ink[1] * 0.75 + 0.08, 0.55),
            min(ink[2] * 0.75 + 0.08, 0.55),
            1,
        )
        self._subtitle = WatercolorText(
            text=subtitle,
            font_size=UIStyle.FONT_MD,
            fill=sub_fill,
            glow=sub_glow,
            bold=False,
            italic=True,
            size_hint=(1, None),
            height=UIStyle.FONT_MD * 1.2,
        )
        self.add_widget(Widget(size_hint=(1, 1)))
        self.add_widget(self._title)
        self.add_widget(self._subtitle)
        self.add_widget(Widget(size_hint=(1, 1)))

        self.bind(pos=self._update_graphics, size=self._update_graphics)
        self.bind(state=self._on_state)

    def _on_state(self, *_):
        self._pressed = self.state == "down"
        if self._pressed:
            self.bg_color_instr.rgba = UIStyle.BUTTON_BG_DOWN
            self.border_color_instr.rgba = UIStyle.BORDER_COLOR_DOWN
        else:
            self.bg_color_instr.rgba = UIStyle.BUTTON_BG
            self.border_color_instr.rgba = UIStyle.BORDER_COLOR
        self._update_graphics()

    def _update_graphics(self, *_):
        shadow = dp(2) if self._pressed else dp(5)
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
