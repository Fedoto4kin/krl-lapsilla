from paths import asset_path
from widgets.nav_button import NavButton


class NextButton(NavButton):
    """Right nav; wash pulse shared with Back."""

    def __init__(self, **kwargs):
        super().__init__(
            source=asset_path("assets/images/ui/next_arrow.png"),
            wash=asset_path("assets/images/ui/next_wash.png"),
            **kwargs,
        )
        self._callback = None

    def set_callback(self, callback):
        self._callback = callback

    def on_release(self):
        if self._callback:
            self._callback()
