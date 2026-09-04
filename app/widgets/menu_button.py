from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Line
from widgets.hover_behavior import HoverBehavior
from widgets.ui_style import UIStyle


class MenuButton(HoverBehavior, Button):
    def __init__(self, **kwargs):
        super().__init__(
            markup=True,
            background_normal="",
            background_down="",
            background_disabled_normal="",
            background_disabled_down="",
            border=(0, 0, 0, 0),
            background_color=(0, 0, 0, 0),  # убираем непрозрачный фон Button
            color=UIStyle.TEXT_COLOR,
            halign="center",
            valign="middle",
            **kwargs
        )

        with self.canvas.before:
            # полупрозрачный фон
            self.bg_color_instr = Color(1, 1, 1, 0.5)
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[UIStyle.RADIUS]
            )

            # белая обводка
            self.border_color_instr = Color(1, 1, 1, 1)
            self.border_line = Line(
                rounded_rectangle=(
                    self.x,
                    self.y,
                    self.width,
                    self.height,
                    UIStyle.RADIUS
                ),
                width=UIStyle.BORDER_WIDTH
            )

        self.bind(pos=self._update_graphics, size=self._update_graphics)
        self.bind(size=self._update_text_size)

    def _update_graphics(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

        self.border_line.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            UIStyle.RADIUS
        )

    def _update_text_size(self, *_):
        self.text_size = (self.width, None)
