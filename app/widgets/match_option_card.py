from kivy.metrics import dp, sp
from kivy.uix.label import Label

from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


class MatchOptionCard(FlipCard):
    """Option card with ✓/✕ overlay; scale/flip come from FlipCard."""

    def __init__(self, front_image: str, front_label: str, option_key: str, **kwargs):
        # Back starts as a copy of front; replaced on wrong-answer reveal.
        super().__init__(
            front_image=front_image,
            front_label=front_label,
            back_image=front_image,
            back_label=front_label,
            **kwargs
        )
        self.option_key = option_key

        self.mark = Label(
            text="",
            font_size=sp(42),
            bold=True,
            color=(0.15, 0.7, 0.25, 1),
            size_hint=(None, None),
            size=(dp(56), dp(56)),
            opacity=0,
            halign="center",
            valign="middle",
        )
        self.mark.bind(size=self.mark.setter("text_size"))
        self.add_widget(self.mark)
        self.bind(pos=self._place_mark, size=self._place_mark)

    def _place_mark(self, *_):
        self.mark.center_x = self.center_x
        self.mark.top = self.top - dp(4)

    def _raise_mark(self):
        if self.mark.parent is self:
            self.remove_widget(self.mark)
            self.add_widget(self.mark)

    def set_back_content(self, image: str, label: str):
        super().set_back_content(image, label)
        self._raise_mark()

    def show_mark(self, kind: str):
        if kind == "ok":
            self.mark.text = "✓"
            self.mark.color = (0.15, 0.72, 0.28, 1)
        else:
            self.mark.text = "✕"
            self.mark.color = (0.85, 0.28, 0.22, 1)
        self.mark.opacity = 1
        self._raise_mark()

    def clear_mark(self):
        self.mark.opacity = 0
        self.mark.text = ""

    def enlarge(self, on_complete=None, scale=None):
        # Match uses slightly smaller peak than explore
        super().enlarge(
            on_complete=on_complete,
            scale=scale if scale is not None else UIStyle.MATCH_PULSE_SCALE,
        )
