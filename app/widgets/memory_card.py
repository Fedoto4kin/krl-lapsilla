"""Face-down card for the baby finale. The shirt is a flat wash, no extra art."""

from kivy.animation import Animation
from kivy.graphics import Color, PopMatrix, PushMatrix, RoundedRectangle, Scale
from kivy.properties import NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from paths import asset_path
from widgets.ui_style import UIStyle


class MemoryCard(ButtonBehavior, FloatLayout):
    """Starts face down. ``flip_up`` / ``flip_down`` crossfade the picture."""

    image_scale = NumericProperty(1.0)

    def __init__(self, source: str, label: str, **kwargs):
        super().__init__(**kwargs)
        self.face_up = False
        self.is_animating = False
        self.locked = False
        self.tap_handler = None
        self.meta = {}

        with self.canvas.before:
            Color(0.93, 0.86, 0.74, 1)
            self._shirt = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[UIStyle.CARD_RADIUS],
            )
        self.bind(pos=self._sync_shirt, size=self._sync_shirt)

        # FloatLayout does not move a child onto the card unless pos_hint
        # is set; without it the picture stays at (0, 0) and the cell is blank.
        face = BoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[
                UIStyle.CARD_PADDING,
                UIStyle.CARD_TOP_PADDING,
                UIStyle.CARD_PADDING,
                UIStyle.CARD_BOTTOM_PADDING,
            ],
            spacing=UIStyle.CARD_LABEL_GAP,
            opacity=0,
        )
        img = Image(
            source=asset_path(source),
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
        )
        with img.canvas.before:
            PushMatrix()
            self._img_scale = Scale(1, 1, 1)
        with img.canvas.after:
            PopMatrix()
        img.bind(pos=self._apply_image_scale, size=self._apply_image_scale)
        self.bind(image_scale=self._apply_image_scale)
        self._img = img
        face.add_widget(img)
        face.add_widget(Label(
            text=(label or "").upper(),
            font_size=UIStyle.CARD_LABEL_FONT,
            bold=True,
            color=(0.1, 0.1, 0.1, 1),
            size_hint=(1, None),
            height=UIStyle.CARD_LABEL_HEIGHT,
            halign="center",
            valign="middle",
        ))
        self._face = face
        self.add_widget(face)

    def _sync_shirt(self, *_):
        self._shirt.pos = self.pos
        self._shirt.size = self.size

    def _apply_image_scale(self, *_):
        instr = getattr(self, "_img_scale", None)
        img = getattr(self, "_img", None)
        if instr is None or img is None:
            return
        instr.origin = img.center
        instr.x = self.image_scale
        instr.y = self.image_scale

    def enlarge_image(self, on_complete=None, scale=None, duration=None):
        target = scale if scale is not None else UIStyle.MATCH_SUBJECT_ENLARGE_SCALE
        length = duration if duration is not None else UIStyle.MATCH_SUBJECT_ENLARGE_DURATION
        anim = Animation(image_scale=target, duration=length)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def shrink_image(self, on_complete=None, duration=None):
        length = duration if duration is not None else UIStyle.MATCH_SUBJECT_ENLARGE_DURATION
        anim = Animation(image_scale=1.0, duration=length)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def set_tap_handler(self, handler):
        self.tap_handler = handler

    def on_release(self):
        if self.locked or self.disabled or self.is_animating:
            return
        if self.tap_handler:
            self.tap_handler(self)

    def flip_up(self, on_complete=None):
        if self.face_up and not self.is_animating:
            if on_complete:
                on_complete()
            return
        Animation.cancel_all(self._face, "opacity")
        self.is_animating = True
        self.face_up = True
        anim = Animation(opacity=1, duration=0.18)

        def done(*_):
            self.is_animating = False
            if on_complete:
                on_complete()

        anim.bind(on_complete=done)
        anim.start(self._face)

    def flip_down(self, on_complete=None):
        if not self.face_up and not self.is_animating:
            if on_complete:
                on_complete()
            return
        Animation.cancel_all(self._face, "opacity")
        self.is_animating = True
        anim = Animation(opacity=0, duration=0.18)

        def done(*_):
            self.face_up = False
            self.is_animating = False
            if on_complete:
                on_complete()

        anim.bind(on_complete=done)
        anim.start(self._face)
