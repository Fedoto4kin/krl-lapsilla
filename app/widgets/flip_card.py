from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.animation import Animation
from kivy.graphics import Color, RoundedRectangle
from widgets.ui_style import UIStyle


class FlipCard(FloatLayout, ButtonBehavior):
    def __init__(self, front_image: str, front_label: str,
                 back_image: str, back_label: str, **kwargs):
        super().__init__(**kwargs)
        self.is_flipped = False
        self.is_animating = False
        self.flip_callback = None

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[UIStyle.CARD_RADIUS]
            )
        self.bind(pos=self._update_bg, size=self._update_bg)

        self.front_widget = self._make_side(front_image, front_label)
        self.add_widget(self.front_widget)

        self.back_widget = self._make_side(back_image, back_label)
        self.back_widget.opacity = 0
        self.add_widget(self.back_widget)

        self.bind(size=self._update_sides, pos=self._update_sides)

    def _update_sides(self, *_):
        self.front_widget.size = self.size
        self.front_widget.pos = self.pos
        self.back_widget.size = self.size
        self.back_widget.pos = self.pos

    def _make_side(self, image: str, label: str) -> BoxLayout:
        side = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=self.size,
            pos=self.pos,
            padding=[UIStyle.CARD_PADDING, UIStyle.CARD_TOP_PADDING,
                     UIStyle.CARD_PADDING, UIStyle.CARD_PADDING]
        )

        side.add_widget(Image(
            source=image,
            size_hint=(1, 1),
            fit_mode="contain"
        ))

        side.add_widget(Label(
            text=label,
            font_size=UIStyle.FONT_MD,
            bold=True,
            color=(0.1, 0.1, 0.1, 1),
            size_hint=(1, None),
            height=UIStyle.CARD_LABEL_HEIGHT,
            halign="center",
            valign="middle"
        ))

        return side

    def _update_bg(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            return True
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self.on_release()
            return True
        return False

    def on_release(self):
        if self.is_animating:
            return
        if not self.is_flipped:
            self._flip_to_back()
        else:
            self._flip_to_front()

    def _flip_to_back(self):
        self.is_animating = True
        anim = Animation(opacity=0, duration=0.15)
        anim.bind(on_complete=lambda *_: self._swap_to_back())
        anim.start(self.front_widget)

    def _swap_to_back(self):
        self.front_widget.opacity = 0
        self.back_widget.opacity = 0
        self.is_flipped = True
        anim = Animation(opacity=1, duration=0.15)
        anim.bind(on_complete=lambda *_: setattr(self, 'is_animating', False))
        anim.start(self.back_widget)
        if self.flip_callback:
            self.flip_callback(self)

    def _flip_to_front(self):
        self.is_animating = True
        anim = Animation(opacity=0, duration=0.15)
        anim.bind(on_complete=lambda *_: self._swap_to_front())
        anim.start(self.back_widget)

    def _swap_to_front(self):
        self.back_widget.opacity = 0
        self.front_widget.opacity = 0
        self.is_flipped = False
        anim = Animation(opacity=1, duration=0.15)
        anim.bind(on_complete=lambda *_: setattr(self, 'is_animating', False))
        anim.start(self.front_widget)

    def set_flip_callback(self, callback):
        self.flip_callback = callback
