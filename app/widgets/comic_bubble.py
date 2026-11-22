"""Comic speech bubble: thin sketch stroke + light watercolor wash."""

from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, Triangle
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label

from widgets.ui_style import UIStyle


PHRASE_CAPS = {
    "hyvin": "HYVIN",
    "ka": "KA",
    "da": "DA",
    "verno": "VERNO",
    "oigie": "OIGIE",
    "toži": "TOŽI",
    "molocca": "MOLOČČA",
    "ei": "EI",
    "valehuš": "VALEHUŠ",
}


class ComicBubble(FloatLayout):
    """Bubble from the right page edge; tail points right into the margin."""

    WASH_OK = (1.0, 0.97, 0.92, 0.98)
    WASH_BAD = (1.0, 0.94, 0.93, 0.98)
    LINE_OK = (0.88, 0.40, 0.10, 1)
    LINE_BAD = (0.78, 0.18, 0.14, 1)
    TEXT_OK = (0.08, 0.06, 0.05, 1)
    TEXT_BAD = (0.08, 0.06, 0.05, 1)

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(168), dp(88)))
        kwargs.setdefault("opacity", 0)
        super().__init__(**kwargs)
        self.disabled = True
        self._tail_w = dp(24)

        with self.canvas.before:
            self._wash_color = Color(*self.WASH_OK)
            self._wash = Ellipse()
            self._tail_wash_color = Color(*self.WASH_OK)
            self._tail_wash = Triangle(points=[0, 0, 0, 0, 0, 0])

            self._line_color = Color(*self.LINE_OK)
            self._stroke = Line(width=dp(1.35), cap="round", joint="round")
            self._tail_stroke = Line(width=dp(1.35), cap="round", joint="round")

        self._label = Label(
            text="",
            font_size=UIStyle.FONT_XL,
            bold=True,
            color=self.TEXT_OK,
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.add_widget(self._label)
        self.bind(pos=self._redraw, size=self._redraw)

    def collide_point(self, x, y):
        return False

    def _redraw(self, *_):
        # Parent-local coords for the oval (tail strip on the right)
        bw = max(self.width - self._tail_w, 1)
        bh = self.height
        bx, by = 0, 0

        # Canvas instructions use window/parent absolute coords
        ax, ay = self.x, self.y
        self._wash.pos = (ax + bx, ay + by)
        self._wash.size = (bw, bh)

        pad = dp(1.5)
        self._stroke.ellipse = (
            ax + bx + pad,
            ay + by + pad,
            bw - pad * 2,
            bh - pad * 2,
        )

        cy = ay + by + bh * 0.5
        tip_x = ax + self.width - dp(1)
        base_x = ax + bx + bw - dp(4)
        top = cy + dp(12)
        bot = cy - dp(12)
        self._tail_wash.points = [base_x, top, base_x, bot, tip_x, cy]
        self._tail_stroke.points = [base_x, top, tip_x, cy, base_x, bot]

        # Label pos is relative to this FloatLayout — NOT absolute
        self._label.size = (bw - dp(12), bh - dp(6))
        self._label.pos = (bx + dp(6), by + dp(3))
        self._label.text_size = self._label.size
        self._label.halign = "center"
        self._label.valign = "middle"

    def show(self, phrase_id: str, kind: str = "ok"):
        ok = kind == "ok"
        self._wash_color.rgba = self.WASH_OK if ok else self.WASH_BAD
        self._tail_wash_color.rgba = self.WASH_OK if ok else self.WASH_BAD
        self._line_color.rgba = self.LINE_OK if ok else self.LINE_BAD
        self._label.color = self.TEXT_OK if ok else self.TEXT_BAD
        self._label.text = PHRASE_CAPS.get(phrase_id, phrase_id.upper())
        self.opacity = 0
        self._redraw()
        Animation(opacity=1, d=0.12).start(self)

    def hide(self, on_complete=None):
        anim = Animation(opacity=0, d=0.12)

        def _done(*_):
            self._label.text = ""
            if on_complete:
                on_complete()

        anim.bind(on_complete=_done)
        anim.start(self)
