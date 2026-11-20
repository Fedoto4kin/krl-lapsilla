from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.behaviors import ButtonBehavior

from paths import asset_path
from widgets.muted_badge import MutedBadge


class LabeledImage(ButtonBehavior, BoxLayout):
    def __init__(self, source: str, label: str, font_size: int = 48,
                 muted=False, **kwargs):
        kwargs.pop("label_offset", None)  # убираем до передачи в super()
        super().__init__(orientation="vertical", **kwargs)

        img_slot = FloatLayout(size_hint=(1, 1))
        img = Image(
            source=asset_path(source),
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True,
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        img_slot.add_widget(img)
        if muted:
            badge = MutedBadge()

            def _place(*_):
                badge.pos = (
                    img_slot.x + img_slot.width - badge.width - dp(8),
                    img_slot.y + img_slot.height - badge.height - dp(8),
                )

            img_slot.bind(pos=_place, size=_place)
            img_slot.add_widget(badge)
            _place()

        self.add_widget(img_slot)

        self.add_widget(Label(
            text=label,
            font_size=font_size,
            bold=True,
            color=(0, 0, 0, 1),
            size_hint=(1, None),
            height=font_size * 1.4
        ))
