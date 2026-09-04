from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.behaviors import ButtonBehavior


class LabeledImage(ButtonBehavior, BoxLayout):
    def __init__(self, source: str, label: str, font_size: int = 48, **kwargs):
        kwargs.pop("label_offset", None)  # убираем до передачи в super()
        super().__init__(orientation="vertical", **kwargs)

        self.add_widget(Image(
            source=source,
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True
        ))

        self.add_widget(Label(
            text=label,
            font_size=font_size,
            bold=True,
            color=(0, 0, 0, 1),
            size_hint=(1, None),
            height=font_size * 1.4
        ))