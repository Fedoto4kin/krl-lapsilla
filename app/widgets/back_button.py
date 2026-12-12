from kivy.app import App

from paths import asset_path
from widgets.nav_button import NavButton


class BackButton(NavButton):
    """Left nav; wash pulse shared with Next."""

    def __init__(self, **kwargs):
        super().__init__(
            source=asset_path("assets/images/ui/back_arrow.png"),
            wash=asset_path("assets/images/ui/back_wash.png"),
            **kwargs,
        )

    def on_release(self):
        App.get_running_app().go_back()
