"""Soft watercolor glow behind crisp readable fill."""

from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label


def _glow_layers(glow):
    """Light bloom only — keep fill crisp and readable."""
    r, g, b = glow[0], glow[1], glow[2]
    return (
        dict(
            outline_width=dp(5),
            color=(r, g, b, 0.12),
            outline_color=(r, g, b, 0.28),
        ),
        dict(
            outline_width=dp(2.5),
            color=(r, g, b, 0.18),
            outline_color=(r, g, b, 0.40),
        ),
    )


class WatercolorText(FloatLayout):
    """Ink fill + soft colored wash (does not wash out the letters)."""

    def __init__(
        self,
        text="",
        font_size=32,
        fill=(0.12, 0.35, 0.55, 1),
        glow=(0.55, 0.78, 0.95, 1),
        bold=True,
        italic=False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._labels = []

        for layer in _glow_layers(glow):
            lab = Label(
                text=text,
                font_size=font_size,
                bold=bold,
                italic=italic,
                halign="center",
                valign="middle",
                size_hint=(1, 1),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
                **layer,
            )
            self.add_widget(lab)
            self._labels.append(lab)

        fill_lab = Label(
            text=text,
            font_size=font_size,
            bold=bold,
            italic=italic,
            color=fill,
            outline_width=0,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.add_widget(fill_lab)
        self._labels.append(fill_lab)

        self.bind(size=self._sync, pos=self._sync)

    def _sync(self, *_):
        width = max(self.width, 1)
        for lab in self._labels:
            lab.text_size = (width, None)
            lab.halign = "center"
