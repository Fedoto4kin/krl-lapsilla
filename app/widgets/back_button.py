from kivy.animation import Animation
from kivy.app import App

from paths import asset_path
from widgets.nav_button import NavButton


class BackButton(NavButton):
    """Same blink as Next's wash: the whole control fades and returns."""

    def __init__(self, **kwargs):
        super().__init__(source=asset_path("assets/images/ui/back.png"), **kwargs)
        self._pulse = None

    def start_pulse(self):
        self.stop_pulse()
        self.opacity = 1
        anim = (
            Animation(opacity=0.35, duration=0.55)
            + Animation(opacity=1.0, duration=0.55)
        )
        anim.repeat = True
        self._pulse = anim
        anim.start(self)

    def stop_pulse(self):
        if self._pulse is not None:
            self._pulse.cancel(self)
            self._pulse = None
        self.opacity = 1

    def on_release(self):
        App.get_running_app().go_back()
