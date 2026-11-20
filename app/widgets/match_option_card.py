from kivy.metrics import dp
from kivy.uix.image import Image

from paths import asset_path
from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


class MatchOptionCard(FlipCard):
    """Option card with yes/no icon overlay; scale/flip come from FlipCard."""

    _ICON = {
        "ok": "assets/images/ui/yes.png",
        "bad": "assets/images/ui/no.png",
    }

    def __init__(self, front_image: str, front_label: str, option_key: str,
                 muted=False, **kwargs):
        # Back starts as a copy of front; replaced on wrong-answer reveal.
        super().__init__(
            front_image=front_image,
            front_label=front_label,
            back_image=front_image,
            back_label=front_label,
            front_muted=muted,
            back_muted=muted,
            **kwargs
        )
        self.option_key = option_key

        self.mark = Image(
            source="",
            size_hint=(None, None),
            size=(dp(72), dp(72)),
            opacity=0,
            allow_stretch=True,
            keep_ratio=True,
        )
        self.add_widget(self.mark)
        self.bind(pos=self._place_mark, size=self._place_mark)

    def _place_mark(self, *_):
        # Top-left; nudged down/in so more of the mark sits on the image
        self.mark.top = self.top - dp(18)
        self.mark.x = self.x + dp(6) + self.mark.width * 0.5

    def _raise_mark(self):
        if self.mark.parent is self:
            self.remove_widget(self.mark)
            self.add_widget(self.mark)

    def set_back_content(self, image: str, label: str, muted=False):
        super().set_back_content(image, label, muted=muted)
        self._raise_mark()

    def show_mark(self, kind: str):
        rel = self._ICON.get(kind)
        if not rel:
            self.clear_mark()
            return
        self.mark.source = asset_path(rel)
        self.mark.opacity = 1
        self._raise_mark()

    def clear_mark(self):
        self.mark.opacity = 0
        self.mark.source = ""

    def enlarge(self, on_complete=None, scale=None):
        # Match uses slightly smaller peak than explore
        super().enlarge(
            on_complete=on_complete,
            scale=scale if scale is not None else UIStyle.MATCH_PULSE_SCALE,
        )
