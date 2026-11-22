from kivy.animation import Animation
from kivy.metrics import dp
from kivy.uix.image import Image
from kivy.uix.widget import Widget

from services.drag_feed_layout import (
    clamp_park_pos,
    illustration_park_rect,
    park_anchor_on_target,
)
from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


class MatchOptionCard(FlipCard):
    """Option card with yes/no icon overlay; scale/flip come from FlipCard."""

    PARK_SIZE = UIStyle.PARK_SIZE
    # Same as drag-feed: beside the subject near the feet, not on the body.
    PARK_FRAC_X = 0.70
    PARK_PAD_Y = UIStyle.PARK_PAD_Y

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
        self._park_flyer = None

    def enlarge(self, on_complete=None, scale=None):
        # Match uses slightly smaller peak than explore
        super().enlarge(
            on_complete=on_complete,
            scale=scale if scale is not None else UIStyle.MATCH_PULSE_SCALE,
        )

    def park_at(self, target: Widget, playfield: Widget, on_complete=None, duration=0.28):
        """Fly a compact icon to the subject park spot (same anchor as drag-feed).

        The option card stays in the row (hidden) so the layout does not reflow.
        """
        if playfield is None or target is None:
            if on_complete:
                on_complete()
            return

        img = self.front_image
        src = img.source if img is not None else ""

        # Illustration rect is already in playfield space (nested BoxLayouts).
        if img is not None and img.width > 1 and img.height > 1:
            start_x, start_y = float(img.x), float(img.y)
            start_w, start_h = float(img.width), float(img.height)
        else:
            start_x, start_y = float(self.x), float(self.y)
            start_w, start_h = float(self.width), float(self.height)

        park = float(self.PARK_SIZE)
        tx, ty, tw, th = illustration_park_rect(target)
        lx, ly = park_anchor_on_target(
            tx,
            ty,
            tw,
            th,
            frac_x=float(self.PARK_FRAC_X),
            pad_y=float(self.PARK_PAD_Y),
        )
        lx, ly = clamp_park_pos(
            lx,
            ly,
            park,
            max(playfield.width, 1),
            max(playfield.height, 1),
            margin=float(UIStyle.PARK_EDGE_MARGIN),
        )

        self.clear_mark()
        self.opacity = 0

        flyer = Image(
            source=src,
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
            size_hint=(None, None),
            size=(start_w, start_h),
            pos=(start_x, start_y),
        )
        self._park_flyer = flyer
        playfield.add_widget(flyer)

        anim = Animation(pos=(lx, ly), size=(park, park), duration=duration)

        def after(*_):
            flyer.pos = (lx, ly)
            flyer.size = (park, park)
            if on_complete:
                on_complete()

        anim.bind(on_complete=after)
        anim.start(flyer)
