from kivy.animation import Animation
from kivy.graphics import PushMatrix, PopMatrix, Scale
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.behaviors import ButtonBehavior

from paths import asset_path
from widgets.muted_badge import MutedBadge
from widgets.ui_style import UIStyle


class LabeledImage(ButtonBehavior, BoxLayout):
    image_scale = NumericProperty(1.0)

    def __init__(self, source: str, label: str, font_size: int = 48,
                 muted=False, label_height=None, **kwargs):
        kwargs.pop("label_offset", None)  # убираем до передачи в super()
        super().__init__(orientation="vertical", **kwargs)

        img_slot = FloatLayout(size_hint=(1, 1))
        img = Image(
            source=asset_path(source),
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        with img.canvas.before:
            PushMatrix()
            self._img_scale = Scale(1, 1, 1)
        with img.canvas.after:
            PopMatrix()
        img.bind(pos=self._apply_image_scale, size=self._apply_image_scale)
        self._img = img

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

        lh = (
            float(label_height)
            if label_height is not None
            else float(font_size) * 1.4
        )
        self.add_widget(Label(
            text=(label or "").upper(),
            font_size=font_size,
            bold=True,
            color=(0, 0, 0, 1),
            size_hint=(1, None),
            height=lh,
        ))

        self.bind(image_scale=self._apply_image_scale)

    def _apply_image_scale(self, *_):
        instr = getattr(self, "_img_scale", None)
        img = getattr(self, "_img", None)
        if instr is None or img is None:
            return
        instr.origin = img.center
        instr.x = self.image_scale
        instr.y = self.image_scale

    def enlarge_image(self, on_complete=None, scale=None, duration=None):
        target = scale if scale is not None else UIStyle.EXPLORE_ENLARGE_SCALE
        d = duration if duration is not None else UIStyle.EXPLORE_ENLARGE_DURATION
        anim = Animation(image_scale=target, duration=d)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def shrink_image(self, on_complete=None, duration=None):
        d = duration if duration is not None else UIStyle.EXPLORE_ENLARGE_DURATION
        anim = Animation(image_scale=1.0, duration=d)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)
