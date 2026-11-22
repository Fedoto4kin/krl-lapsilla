"""Face-down card for the baby finale.

Shirt = wash + ink rim + «?» so the cell reads as a tappable card, not a blank.
"""

from kivy.animation import Animation
from kivy.graphics import Color, Line, PopMatrix, PushMatrix, RoundedRectangle, Scale
from kivy.metrics import dp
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
    SHIRT_FILL = (0.93, 0.86, 0.74, 1)

    def __init__(self, source: str, label: str, **kwargs):
        super().__init__(**kwargs)
        self.face_up = False
        self.is_animating = False
        self.locked = False
        self.tap_handler = None
        self.meta = {}

        with self.canvas.before:
            Color(*self.SHIRT_FILL)
            self._shirt = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[UIStyle.CARD_RADIUS],
            )
            Color(*UIStyle.BORDER_COLOR)
            self._rim = Line(
                rounded_rectangle=(0, 0, 1, 1, float(UIStyle.CARD_RADIUS)),
                width=float(UIStyle.BORDER_WIDTH),
            )
            Color(0.08, 0.08, 0.1, 0.18)
            self._inner = Line(
                rounded_rectangle=(0, 0, 1, 1, float(UIStyle.CARD_RADIUS) - 4),
                width=1.2,
            )
        self.bind(pos=self._sync_shirt, size=self._sync_shirt)

        self._hint = Label(
            text="?",
            font_size=UIStyle.FONT_XL * 1.6,
            bold=True,
            color=(0.35, 0.28, 0.2, 0.55),
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
        )
        self.add_widget(self._hint)

        # size_hint + pos_hint: label lives inside face (proven layout).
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
        with face.canvas.before:
            Color(1, 1, 1, 1)
            self._face_bg = RoundedRectangle(
                pos=face.pos,
                size=face.size,
                radius=[UIStyle.CARD_RADIUS],
            )
        face.bind(pos=self._sync_face_bg, size=self._sync_face_bg)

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

        self._word = Label(
            text=(label or "").upper(),
            font_size=UIStyle.CARD_LABEL_FONT,
            bold=True,
            color=(0.1, 0.1, 0.1, 1),
            size_hint=(1, None),
            height=UIStyle.CARD_LABEL_HEIGHT,
            halign="center",
            valign="middle",
        )
        face.add_widget(self._word)
        self._face = face
        self.add_widget(face)

    def _sync_shirt(self, *_):
        self._shirt.pos = self.pos
        self._shirt.size = self.size
        x, y = self.pos
        w, h = self.size
        r = float(UIStyle.CARD_RADIUS)
        self._rim.rounded_rectangle = (x, y, w, h, r)
        inset = float(dp(10))
        inner_r = max(2.0, r - 4)
        self._inner.rounded_rectangle = (
            x + inset,
            y + inset,
            max(0.0, w - 2 * inset),
            max(0.0, h - 2 * inset),
            inner_r,
        )

    def _sync_face_bg(self, *_):
        self._face_bg.pos = self._face.pos
        self._face_bg.size = self._face.size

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

    def keep_face_visible(self):
        """After pulse / lock — word must stay with the picture."""
        if self.face_up:
            self._face.opacity = 1

    def shrink_image(self, on_complete=None, duration=None):
        length = duration if duration is not None else UIStyle.MATCH_SUBJECT_ENLARGE_DURATION
        anim = Animation(image_scale=1.0, duration=length)

        def done(*_):
            self.keep_face_visible()
            if on_complete:
                on_complete()

        anim.bind(on_complete=done)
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
        Animation.cancel_all(self._hint, "opacity")
        self.is_animating = True
        self.face_up = True
        Animation(opacity=0, duration=0.12).start(self._hint)
        anim = Animation(opacity=1, duration=0.18)

        def done(*_):
            self.is_animating = False
            self._face.opacity = 1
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
        Animation.cancel_all(self._hint, "opacity")
        self.is_animating = True
        anim = Animation(opacity=0, duration=0.18)

        def done(*_):
            self.face_up = False
            self.is_animating = False
            Animation(opacity=1, duration=0.12).start(self._hint)
            if on_complete:
                on_complete()

        anim.bind(on_complete=done)
        anim.start(self._face)
