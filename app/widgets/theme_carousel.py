"""Golden Axe-style turntable: cards orbit on an ellipse (no scroll strip)."""

import math

from kivy.animation import Animation
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout

from widgets.theme_card import ThemeCard


_ANIM_D = 0.34
# Finger taps jitter more than a mouse click; 48dp caused false swipes
# (lost clicks) and missed intentional swipes when the anim was still running.
_SWIPE_THRESHOLD = dp(72)

# Ellipse in parent coords (fractions of size). φ=0 is front (toward viewer).
_RX = 0.30
_RY = 0.10
_CY = 0.3875
# Front card size / back card size (fractions of parent).
_W_FRONT, _H_FRONT = 0.48, 0.70
_W_BACK, _H_BACK = 0.24, 0.42
_OP_FRONT, _OP_BACK = 1.0, 0.50


class ThemeCarousel(FloatLayout):
    """Cards sit on a circle; rotate swings them around the turntable."""

    angle = NumericProperty(0.0)

    def __init__(self, items=None, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.items = list(items or [])
        self.on_select = on_select
        self._animating = False
        self._swiped = False
        self._swipe_dir = 0
        self._pending_dir = 0
        self._cards = []

        for i, item in enumerate(self.items):
            card = ThemeCard(size_hint=(None, None))
            card.item_index = i
            card.set_item(item)
            card.bind(on_release=self._on_card_release)
            self._cards.append(card)
            self.add_widget(card)

        self.bind(
            angle=self._layout_from_angle,
            pos=self._layout_from_angle,
            size=self._layout_from_angle,
        )
        self._layout_from_angle()

    def set_done_flags(self, flags: list[bool]):
        """Mark finished themes. Extra flags are ignored; missing stay false."""
        for i, card in enumerate(self._cards):
            card.done = bool(flags[i]) if i < len(flags) else False

    def set_locked_flags(self, flags: list[bool]):
        """Lock themes the current play mode does not open."""
        for i, card in enumerate(self._cards):
            card.locked = bool(flags[i]) if i < len(flags) else False

    def _n(self) -> int:
        return max(len(self._cards), 1)

    def _step(self) -> float:
        return 2.0 * math.pi / self._n()

    def _focus_index(self) -> int:
        if not self._cards:
            return 0
        # Item i is at φ = angle + i*step; front when φ ≡ 0 (mod 2π).
        raw = (-self.angle / self._step()) % self._n()
        return int(round(raw)) % self._n()

    def _card_pose(self, item_index: int):
        φ = self.angle + item_index * self._step()
        # depth 1 at front (φ=0), ~0.25 at ±120° for n=3
        depth = (math.cos(φ) + 1.0) * 0.5
        cx = self.x + self.width * (0.5 + _RX * math.sin(φ))
        # Front sits slightly lower (closer); back rises on the ellipse.
        cy = self.y + self.height * (_CY + _RY * math.cos(φ))
        w = self.width * (_W_BACK + (_W_FRONT - _W_BACK) * depth)
        h = self.height * (_H_BACK + (_H_FRONT - _H_BACK) * depth)
        opacity = _OP_BACK + (_OP_FRONT - _OP_BACK) * depth
        focused = depth >= 0.85
        return {
            "x": cx - w / 2,
            "y": cy - h / 2,
            "width": w,
            "height": h,
            "card_opacity": opacity,
            "focused": focused,
            "depth": depth,
        }

    def _layout_from_angle(self, *_):
        if not self._cards:
            return
        posed = []
        for card in self._cards:
            pose = self._card_pose(card.item_index)
            card.x = pose["x"]
            card.y = pose["y"]
            card.width = pose["width"]
            card.height = pose["height"]
            card.card_opacity = pose["card_opacity"]
            card.focused = pose["focused"]
            posed.append((pose["depth"], card))

        # Back under, front on top — only reorder when sequence changes.
        posed.sort(key=lambda t: t[0])
        desired_back_to_front = [card for _, card in posed]
        # children[0] is topmost; compare top-first order.
        current_top_first = [c for c in self.children if c in self._cards]
        desired_top_first = list(reversed(desired_back_to_front))
        if current_top_first != desired_top_first:
            for card in desired_back_to_front:
                if card.parent is self:
                    self.remove_widget(card)
                    self.add_widget(card)

    def rotate(self, direction: int):
        if not self._cards or direction == 0:
            return
        direction = 1 if direction > 0 else -1
        if self._animating:
            # Keep the latest swipe; apply when the current turn finishes.
            self._pending_dir = direction
            return
        self._animating = True
        self._pending_dir = 0
        # +1 → next item to front → angle decreases by one step.
        target = self.angle - direction * self._step()
        anim = Animation(angle=target, d=_ANIM_D, t="out_cubic")

        def _done(*_):
            # Normalize angle to keep numbers small.
            self.angle = self.angle % (2.0 * math.pi)
            self._animating = False
            pending = self._pending_dir
            self._pending_dir = 0
            if pending:
                self.rotate(pending)

        anim.bind(on_complete=_done)
        anim.start(self)

    def _on_card_release(self, card):
        if self._animating or self._swiped:
            return
        focus = self._focus_index()
        idx = card.item_index
        if idx == focus:
            if card.locked:
                return
            if self.on_select and self.items:
                self.on_select(self.items[focus])
            return
        # Shortest turn toward the tapped card.
        n = self._n()
        delta = (idx - focus) % n
        if delta > n / 2:
            delta -= n
        self.rotate(1 if delta > 0 else -1)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self._swiped = False
            self._swipe_dir = 0
            # Grab alongside ThemeCard (ButtonBehavior): otherwise the card
            # alone owns move/up and swipe never reaches the carousel.
            touch.grab(self)
        return super().on_touch_down(touch)

    def _swipe_dx(self, touch) -> float:
        # Grabbed moves use window space; touch.ox/oy stay in the same space.
        # Do not mix with local coords saved during RelativeLayout (Screen) down.
        return float(touch.x - touch.ox)

    def _mark_swipe(self, touch) -> None:
        if self._swiped:
            return
        dx = self._swipe_dx(touch)
        if abs(dx) >= _SWIPE_THRESHOLD:
            self._swiped = True
            self._swipe_dir = 1 if dx < 0 else -1

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        # Only mark swipe here — do NOT rotate mid-drag. rotate() reorders
        # cards (remove/add), drops the grab, and the WM steals the held
        # touch → focus leaves the windowed app (regression from 113bf4c).
        self._mark_swipe(touch)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        self._mark_swipe(touch)
        if self._swiped and self._swipe_dir:
            self.rotate(self._swipe_dir)
        # Keep _swiped until next down so card on_release is suppressed.
        return True
