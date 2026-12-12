from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.animation import Animation
from kivy.graphics import Color, Line, RoundedRectangle, PushMatrix, PopMatrix, Scale
from kivy.properties import NumericProperty
from kivy.metrics import dp

from paths import asset_path
from widgets.muted_badge import MutedBadge
from widgets.ui_style import UIStyle


class FlipCard(FloatLayout, ButtonBehavior):
    FLIP_HALF = 0.15
    visual_scale = NumericProperty(1.0)  # whole card (match feedback)
    image_scale = NumericProperty(1.0)   # image only (explore)

    _MARK_ICON = {
        "ok": "assets/images/ui/yes.png",
        "bad": "assets/images/ui/no.png",
    }

    def __init__(self, front_image: str, front_label: str,
                 back_image: str, back_label: str,
                 front_muted=False, back_muted=False, **kwargs):
        super().__init__(**kwargs)
        # Touch-up after grab can arrive in window coords (Screen RelativeLayout);
        # fire release without a second local collide (same as ThemeCard / MapNode).
        self.always_release = True
        self.is_flipped = False
        self.is_animating = False
        self.tap_handler = None
        self._pending_complete = None
        self.meta = {}
        self.front_image = None
        self.back_image = None
        self._front_img_scale = None
        self._back_img_scale = None
        self.front_muted = front_muted
        self.back_muted = back_muted
        self.locked = False  # incomplete audio: visible but not tappable

        # White plate + ink rim: options read as tap-cards, unlike borderless drag.
        with self.canvas.before:
            PushMatrix()
            self._scale_instr = Scale(1, 1, 1)
            Color(1, 1, 1, 1)
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[UIStyle.CARD_RADIUS]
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
        with self.canvas.after:
            PopMatrix()

        self.bind(pos=self._update_bg, size=self._update_bg)
        self.bind(
            visual_scale=self._apply_visual_scale,
            pos=self._apply_visual_scale,
            size=self._apply_visual_scale,
        )
        self.bind(
            image_scale=self._apply_image_scale,
            pos=self._apply_image_scale,
            size=self._apply_image_scale,
        )

        self.front_widget, self.front_image, self._front_img_scale = (
            self._make_side(front_image, front_label, muted=front_muted)
        )
        self.add_widget(self.front_widget)

        self.back_widget, self.back_image, self._back_img_scale = (
            self._make_side(back_image, back_label, muted=back_muted)
        )
        self.back_widget.opacity = 0
        self.add_widget(self.back_widget)

        self.mark = Image(
            source="",
            size_hint=(None, None),
            size=(dp(72), dp(72)),
            opacity=0,
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
        )
        self.add_widget(self.mark)
        self.bind(pos=self._place_mark, size=self._place_mark)

        self.bind(size=self._update_sides, pos=self._update_sides)

    def _apply_visual_scale(self, *_):
        self._scale_instr.origin = self.center
        self._scale_instr.x = self.visual_scale
        self._scale_instr.y = self.visual_scale

    def _apply_image_scale(self, *_):
        for img, instr in (
            (self.front_image, self._front_img_scale),
            (self.back_image, self._back_img_scale),
        ):
            if img is None or instr is None:
                continue
            instr.origin = img.center
            instr.x = self.image_scale
            instr.y = self.image_scale

    def _update_sides(self, *_):
        self.front_widget.size = self.size
        self.front_widget.pos = self.pos
        self.back_widget.size = self.size
        self.back_widget.pos = self.pos
        self._apply_image_scale()

    def _make_side(self, image: str, label: str, muted=False):
        side = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=self.size,
            pos=self.pos,
            spacing=UIStyle.CARD_LABEL_GAP,
            padding=[
                UIStyle.CARD_PADDING,
                UIStyle.CARD_TOP_PADDING,
                UIStyle.CARD_PADDING,
                UIStyle.CARD_BOTTOM_PADDING,
            ],
        )

        img_slot = FloatLayout(size_hint=(1, 1))
        img = Image(
            source=asset_path(image),
            size_hint=(None, None),
            fit_mode="contain",
            mipmap=True,
        )

        def sync_img(*_):
            img.size = img_slot.size
            img.pos = img_slot.pos

        img_slot.bind(size=sync_img, pos=sync_img)
        sync_img()

        with img.canvas.before:
            PushMatrix()
            scale_instr = Scale(1, 1, 1)
        with img.canvas.after:
            PopMatrix()

        img.bind(pos=lambda *_: self._apply_image_scale(),
                 size=lambda *_: self._apply_image_scale())

        img_slot.add_widget(img)
        if muted:
            badge = MutedBadge(
                pos_hint={"right": 1, "top": 1},
                size_hint=(None, None),
            )

            def _place_badge(*_):
                badge.pos = (
                    img_slot.x + img_slot.width - badge.width - dp(4),
                    img_slot.y + img_slot.height - badge.height - dp(4),
                )

            img_slot.bind(pos=_place_badge, size=_place_badge)
            img_slot.add_widget(badge)
            _place_badge()

        side.add_widget(img_slot)

        side.add_widget(Label(
            text=(label or "").upper(),
            font_size=UIStyle.CARD_LABEL_FONT,
            bold=True,
            color=(0.1, 0.1, 0.1, 1),
            size_hint=(1, None),
            height=UIStyle.CARD_LABEL_HEIGHT,
            halign="center",
            valign="middle"
        ))

        return side, img, scale_instr

    def set_back_content(self, image: str, label: str, muted=False):
        """Replace back face (e.g. reveal partner on wrong match)."""
        was_visible = self.back_widget.opacity
        self.remove_widget(self.back_widget)
        self.back_widget, self.back_image, self._back_img_scale = (
            self._make_side(image, label, muted=muted)
        )
        self.back_widget.opacity = was_visible
        self.add_widget(self.back_widget)
        self._update_sides()
        self._apply_image_scale()
        self._raise_mark()

    def _place_mark(self, *_):
        # Top-left; nudged down/in so more of the mark sits on the image
        self.mark.top = self.top - dp(18)
        self.mark.x = self.x + dp(6) + self.mark.width * 0.5

    def _raise_mark(self):
        if self.mark.parent is self:
            self.remove_widget(self.mark)
            self.add_widget(self.mark)

    def show_mark(self, kind: str):
        rel = self._MARK_ICON.get(kind)
        if not rel:
            self.clear_mark()
            return
        self.mark.source = asset_path(rel)
        self.mark.opacity = 1
        self._raise_mark()

    def clear_mark(self):
        self.mark.opacity = 0
        self.mark.source = ""

    def _update_bg(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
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

    def set_locked(self, locked: bool, opacity: float = 0.75):
        """Block taps; dim card (opacity 0.75 = mildly transparent)."""
        self.locked = locked
        self.opacity = opacity if locked else 1.0
        self.disabled = locked

    def on_touch_down(self, touch):
        if self.locked or self.disabled:
            return False
        if self.collide_point(*touch.pos):
            touch.grab(self)
            return True
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if not self.locked and not self.disabled:
                self.on_release()
            return True
        return False

    def set_tap_handler(self, handler):
        """If set, called on tap instead of default toggle."""
        self.tap_handler = handler

    def on_release(self):
        if self.locked or self.disabled or self.is_animating:
            return
        if self.tap_handler:
            self.tap_handler(self)
            return
        if not self.is_flipped:
            self.flip_to_back()
        else:
            self.flip_to_front()

    def enlarge(self, on_complete=None, scale=None):
        """Enlarge whole card (match)."""
        target = scale if scale is not None else UIStyle.MATCH_PULSE_SCALE
        anim = Animation(visual_scale=target, duration=0.18)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def shrink(self, on_complete=None):
        """Shrink whole card back to 1.0."""
        anim = Animation(visual_scale=1.0, duration=0.18)
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def enlarge_image(self, on_complete=None, scale=None, duration=None):
        """Enlarge only the illustration inside the card (explore)."""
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

    def pulse(self, on_complete=None):
        peak = UIStyle.MATCH_PULSE_SCALE
        anim = (
            Animation(visual_scale=peak, duration=0.12)
            + Animation(visual_scale=1.0, duration=0.12)
        )
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(self)

    def reset_visual(self, on_complete=None):
        """Flip to front and reset image/card scale without the explore sequence."""
        def after_flip():
            need_img = abs(self.image_scale - 1.0) >= 0.01
            need_card = abs(self.visual_scale - 1.0) >= 0.01

            def after_img():
                if need_card:
                    self.shrink(on_complete=on_complete)
                elif on_complete:
                    on_complete()

            if need_img:
                self.shrink_image(on_complete=after_img)
            else:
                after_img()

        if self.is_flipped or self.is_animating:
            self.flip_to_front(on_complete=after_flip)
        else:
            after_flip()

    def _chain_after_anim(self, then):
        prev_cb = self._pending_complete

        def chain():
            if prev_cb:
                prev_cb()
            then()

        self._pending_complete = chain

    def flip_to_back(self, on_complete=None):
        if self.is_animating:
            self._chain_after_anim(lambda: self.flip_to_back(on_complete=on_complete))
            return
        if self.is_flipped:
            if on_complete:
                on_complete()
            return
        self.is_animating = True
        self._pending_complete = on_complete
        anim = Animation(opacity=0, duration=self.FLIP_HALF)
        anim.bind(on_complete=lambda *_: self._swap_to_back())
        anim.start(self.front_widget)

    def _swap_to_back(self):
        self.front_widget.opacity = 0
        self.back_widget.opacity = 0
        self.is_flipped = True
        anim = Animation(opacity=1, duration=self.FLIP_HALF)
        anim.bind(on_complete=self._finish_anim)
        anim.start(self.back_widget)

    def flip_to_front(self, on_complete=None):
        if self.is_animating:
            self._chain_after_anim(lambda: self.flip_to_front(on_complete=on_complete))
            return
        if not self.is_flipped:
            if on_complete:
                on_complete()
            return
        self.is_animating = True
        self._pending_complete = on_complete
        anim = Animation(opacity=0, duration=self.FLIP_HALF)
        anim.bind(on_complete=lambda *_: self._swap_to_front())
        anim.start(self.back_widget)

    def _swap_to_front(self):
        self.back_widget.opacity = 0
        self.front_widget.opacity = 0
        self.is_flipped = False
        anim = Animation(opacity=1, duration=self.FLIP_HALF)
        anim.bind(on_complete=self._finish_anim)
        anim.start(self.front_widget)

    def _finish_anim(self, *_):
        self.is_animating = False
        cb = self._pending_complete
        self._pending_complete = None
        if cb:
            cb()
