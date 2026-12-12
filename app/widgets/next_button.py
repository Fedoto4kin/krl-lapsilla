from kivy.animation import Animation
from kivy.graphics import Color, Rectangle
from kivy.properties import NumericProperty

from paths import asset_path
from widgets.nav_button import NavButton


class NextButton(NavButton):
    """Chevron stays still; only the wash behind it pulses."""

    wash_alpha = NumericProperty(1.0)

    def __init__(self, **kwargs):
        super().__init__(
            source=asset_path("assets/images/ui/next_arrow.png"), **kwargs
        )
        self._callback = None
        self._pulse = None
        wash = self._load_texture(asset_path("assets/images/ui/next_wash.png"))
        with self.canvas.before:
            self._wash_color = Color(1, 1, 1, 1)
            self._wash = Rectangle(texture=wash, pos=self.pos, size=self.size)
        self.bind(pos=self._sync_wash, size=self._sync_wash, wash_alpha=self._apply_wash)

    def _sync_wash(self, *_):
        self._wash.pos = self.pos
        self._wash.size = self.size

    def _apply_wash(self, *_):
        self._wash_color.a = float(self.wash_alpha)

    def set_callback(self, callback):
        self._callback = callback

    def start_pulse(self):
        self.stop_pulse()
        self.opacity = 1
        self.wash_alpha = 1.0
        anim = (
            Animation(wash_alpha=0.35, duration=0.55)
            + Animation(wash_alpha=1.0, duration=0.55)
        )
        anim.repeat = True
        self._pulse = anim
        anim.start(self)

    def stop_pulse(self):
        if self._pulse is not None:
            self._pulse.cancel(self)
            self._pulse = None
        self.wash_alpha = 1.0

    def on_release(self):
        if self._callback:
            self._callback()
