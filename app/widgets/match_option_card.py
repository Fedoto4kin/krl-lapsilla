from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


class MatchOptionCard(FlipCard):
    """Option card with yes/no icon overlay; scale/flip come from FlipCard."""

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

    def enlarge(self, on_complete=None, scale=None):
        # Match uses slightly smaller peak than explore
        super().enlarge(
            on_complete=on_complete,
            scale=scale if scale is not None else UIStyle.MATCH_PULSE_SCALE,
        )
