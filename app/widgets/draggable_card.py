from kivy.animation import Animation
from kivy.graphics import PopMatrix, PushMatrix, Scale
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from paths import asset_path
from services.drag_feed_layout import (
    resolve_park_pos,
    should_sync_home,
)
from widgets.muted_badge import MutedBadge
from widgets.ui_style import UIStyle


class DraggableCard(BoxLayout):
    """Food card that always lives on the playfield FloatLayout."""

    DRAG_THRESHOLD = dp(12)
    PARK_SIZE = UIStyle.PARK_SIZE
    image_scale = NumericProperty(1.0)

    def __init__(
        self,
        source: str,
        label: str,
        option_key: str,
        muted=False,
        park_size=None,
        park_frac=None,
        **kwargs,
    ):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("spacing", UIStyle.CARD_LABEL_GAP)
        kwargs.setdefault(
            "padding",
            [
                UIStyle.CARD_PADDING,
                UIStyle.CARD_TOP_PADDING,
                UIStyle.CARD_PADDING,
                UIStyle.CARD_BOTTOM_PADDING,
            ],
        )
        super().__init__(**kwargs)
        self.option_key = option_key
        self.PARK_SIZE = (
            float(park_size)
            if park_size is not None
            else float(UIStyle.PARK_SIZE_MAX)
        )
        self.park_frac = (
            float(park_frac)
            if park_frac is not None
            else float(UIStyle.PARK_FRAC)
        )
        self.playfield = None
        self.home_pos = (0.0, 0.0)
        self.home_size = (dp(100), dp(100))
        self.dragging = False
        self.placed = False
        self._drag_dist2 = 0.0
        self._moved = False
        self._on_drop = None
        self._on_tap = None
        self._on_drag_move = None

        img_slot = FloatLayout(size_hint=(1, 1))
        self._img = Image(
            source=asset_path(source),
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        with self._img.canvas.before:
            PushMatrix()
            self._img_scale = Scale(1, 1, 1)
        with self._img.canvas.after:
            PopMatrix()
        self._img.bind(pos=self._apply_image_scale, size=self._apply_image_scale)
        self.bind(image_scale=self._apply_image_scale)
        img_slot.add_widget(self._img)
        if muted:
            badge = MutedBadge(size_hint=(None, None))

            def _place(*_):
                badge.pos = (
                    img_slot.x + img_slot.width - badge.width - dp(4),
                    img_slot.y + img_slot.height - badge.height - dp(4),
                )

            img_slot.bind(pos=_place, size=_place)
            img_slot.add_widget(badge)

        self.add_widget(img_slot)
        self._label = Label(
            text=(label or "").upper(),
            font_size=UIStyle.CARD_LABEL_FONT,
            bold=True,
            color=(0.1, 0.1, 0.1, 1),
            size_hint=(1, None),
            height=UIStyle.CARD_LABEL_HEIGHT,
            halign="center",
            valign="middle",
        )
        self.add_widget(self._label)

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

    def set_handlers(self, on_drop=None, on_tap=None, on_drag_move=None):
        self._on_drop = on_drop
        self._on_tap = on_tap
        self._on_drag_move = on_drag_move

    def attach_playfield(self, playfield: FloatLayout):
        self.playfield = playfield

    def apply_home(self, pos, size):
        """Set resting rect in playfield space (skip while dragging/placed)."""
        if not should_sync_home(dragging=self.dragging, placed=self.placed):
            return
        self.home_pos = (float(pos[0]), float(pos[1]))
        self.home_size = (float(size[0]), float(size[1]))
        self.pos = self.home_pos
        self.size = self.home_size

    def snap_home(self, on_complete=None, duration=0.2):
        self.dragging = False
        anim = Animation(
            pos=self.home_pos,
            size=self.home_size,
            opacity=1,
            duration=duration,
        )

        def after(*_):
            self.pos = self.home_pos
            self.size = self.home_size
            self.opacity = 1
            self._label.opacity = 1
            if on_complete:
                on_complete()

        anim.bind(on_complete=after)
        anim.start(self)

    def drag_toward(self, target: Widget, on_complete=None, duration=0.4):
        """Animate toward the target center (scripted demo drag before drop)."""
        if target is None:
            if on_complete:
                on_complete()
            return

        if self.playfield is not None and self.parent is self.playfield:
            self.playfield.remove_widget(self)
            self.playfield.add_widget(self)

        self.dragging = True
        anim = Animation(
            center=(float(target.center_x), float(target.center_y)),
            duration=duration,
        )

        def after(*_):
            self.dragging = False
            if on_complete:
                on_complete()

        anim.bind(on_complete=after)
        anim.start(self)

    def park_at(self, target: Widget, on_complete=None, duration=0.28):
        """Park beside the target drawing; size follows the target on fullscreen."""
        if self.playfield is None or target is None:
            if on_complete:
                on_complete()
            return

        parent = self.parent
        if parent is self.playfield:
            parent.remove_widget(self)
            parent.add_widget(self)

        (lx, ly), park = resolve_park_pos(
            target,
            park_frac=self.park_frac,
            park_min=float(UIStyle.PARK_SIZE_MIN),
            park_max=float(self.PARK_SIZE),
            frac_x=float(UIStyle.PARK_FRAC_X),
            frac_y=float(UIStyle.PARK_FRAC_Y),
            layer_w=max(self.playfield.width, 1),
            layer_h=max(self.playfield.height, 1),
            edge_margin=float(UIStyle.PARK_EDGE_MARGIN),
        )

        self.spacing = 0
        self.padding = [0, 0, 0, 0]
        self._label.opacity = 0
        self._label.height = 0
        self.opacity = 1
        self.do_layout()

        anim = Animation(
            pos=(lx, ly),
            size=(park, park),
            opacity=1,
            duration=duration,
        )

        def after(*_):
            self.placed = True
            self.dragging = False
            self.opacity = 1
            self.pos = (lx, ly)
            self.size = (park, park)
            self.do_layout()
            if on_complete:
                on_complete()

        anim.bind(on_complete=after)
        anim.start(self)

    def on_touch_down(self, touch):
        if self.placed or self.disabled:
            return super().on_touch_down(touch)
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        touch.grab(self)
        self._drag_dist2 = 0.0
        self._moved = False
        self.dragging = False
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        if self.playfield is None:
            return True
        self._drag_dist2 += touch.dx * touch.dx + touch.dy * touch.dy
        if not self._moved:
            if self._drag_dist2 < self.DRAG_THRESHOLD ** 2:
                return True
            self._moved = True
            self.dragging = True
            self.playfield.remove_widget(self)
            self.playfield.add_widget(self)
        # Grab: touch.pos is in parent (playfield) coordinates
        self.center = (touch.x, touch.y)
        if self._on_drag_move:
            self._on_drag_move(self)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        was_drag = self.dragging
        self.dragging = False
        if was_drag:
            if self._on_drop:
                self._on_drop(self)
            return True
        if self._on_tap and not self._moved:
            self._on_tap(self)
        return True
