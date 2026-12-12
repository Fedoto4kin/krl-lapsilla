"""Welcome / attract screen: title, optional kiosk attributions, tap to enter."""

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from runtime_settings import KRL_KIOSK
from screens.base.base_screen import BaseScreen
from widgets.attribution_panel import AttributionPanel
from widgets.intro_motifs import IntroMotifs
from widgets.pattern_title import PatternTitle
from widgets.pulse_dot import PulseDot
from widgets.ui_style import UIStyle

_TEAL = (0.12, 0.52, 0.48, 1)
_SUBTITLE = (0.35, 0.38, 0.42, 1)
_CTA_KIOSK = "Коснитесь экрана"
_CTA_APP = "Нажмите, чтобы начать"


class IntroScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._back_btn.opacity = 0
        self._back_btn.disabled = True
        self._built = False
        self._col = None
        self._title = None
        self._subtitle = None
        self._cta = None
        self._gap_title = None
        self._gap_sub = None
        self._pulse = None
        self._gap_cta = None
        self._motifs = None

    def on_enter(self):
        self.opacity = 1
        self._back_btn.opacity = 0
        self._back_btn.disabled = True
        self.hide_next()
        if self._built:
            self._pulse.start()
            self._motifs.start()
            return
        self._built = True

        # Точка и приглашение держат середину окна; заголовок с подзаголовком
        # поднимаются на половину высоты заголовка (см. _layout_hero).
        col = BoxLayout(
            orientation="vertical",
            size_hint=(0.7, None),
            pos_hint={"center_x": 0.5, "center_y": 0.50},
            spacing=0,
        )
        self._title = PatternTitle(
            text="Karielan keildä lapšilla",
            size_hint=(1, None),
        )
        self._title.bind(height=self._layout_hero)
        self._gap_title = Widget(size_hint=(1, None))
        self._subtitle = Label(
            text="Карельский язык — детям",
            italic=True,
            color=_SUBTITLE,
            halign="center",
            valign="middle",
            size_hint=(1, None),
        )
        self._subtitle.bind(
            size=lambda inst, _v: setattr(inst, "text_size", inst.size)
        )
        self._gap_sub = Widget(size_hint=(1, None))
        self._cta = Label(
            text=_CTA_KIOSK if KRL_KIOSK else _CTA_APP,
            color=_TEAL,
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
        )
        self._cta.bind(size=lambda inst, _v: setattr(inst, "text_size", inst.size))
        self._pulse = PulseDot(size_hint=(1, None))
        self._gap_cta = Widget(size_hint=(1, None))

        col.add_widget(self._title)
        col.add_widget(self._gap_title)
        col.add_widget(self._subtitle)
        col.add_widget(self._gap_sub)
        col.add_widget(self._pulse)
        col.add_widget(self._gap_cta)
        col.add_widget(self._cta)
        self._pulse.start()
        self._col = col
        self._motifs = IntroMotifs()
        self.add_widget(self._motifs)
        self.add_widget(col)
        self._motifs.start()
        if KRL_KIOSK:
            self.add_widget(AttributionPanel())
        self.bind(size=self._layout_hero)
        Clock.schedule_once(lambda *_: self._layout_hero(), 0)

    def _layout_hero(self, *_):
        if self._col is None:
            return
        title_fs = float(UIStyle.menu_title_font())
        sub_fs = float(UIStyle.menu_subtitle_font())
        cta_fs = float(
            UIStyle.fit(0.032, min_size=sp(20), max_size=sp(36), axis="height")
        )
        gap_title = float(
            UIStyle.fit(0.012, min_size=dp(6), max_size=dp(16), axis="height")
        )
        gap_sub = float(
            UIStyle.fit(0.012, min_size=dp(6), max_size=dp(16), axis="height")
        )
        pulse_h = float(
            UIStyle.fit(0.072, min_size=dp(48), max_size=dp(100), axis="height")
        )
        gap_cta = float(
            UIStyle.fit(0.014, min_size=dp(8), max_size=dp(18), axis="height")
        )

        self._title.font_size = title_fs
        if self._title.height < 1:
            self._title.height = title_fs * 1.8
        self._gap_title.height = gap_title
        self._subtitle.font_size = sub_fs
        self._subtitle.height = sub_fs * 1.45
        self._pulse.height = pulse_h
        self._gap_cta.height = gap_cta
        self._cta.font_size = cta_fs
        self._cta.height = cta_fs * 1.4

        # Extra air under the subtitle lifts the two lines by half the title.
        # The column grows by the same amount and its centre rises by half of
        # that, so the pulse and the invitation stay on the old midline.
        lift = self._title.height * 0.5
        self._gap_sub.height = gap_sub + lift
        self._col.height = (
            self._title.height
            + gap_title
            + self._subtitle.height
            + gap_sub
            + lift
            + pulse_h
            + gap_cta
            + self._cta.height
        )
        screen_h = float(self.height)
        center_y = 0.50
        if screen_h > 1:
            center_y += (lift * 0.5) / screen_h
        self._col.pos_hint = {"center_x": 0.5, "center_y": center_y}

    def on_leave(self, *_):
        if self._pulse is not None:
            self._pulse.stop()
        if self._motifs is not None:
            self._motifs.stop()

    def on_touch_down(self, touch):
        # Whole screen is the CTA (panel/badge collide_point → False).
        if not self.collide_point(*touch.pos):
            return False
        app = App.get_running_app()
        enter = getattr(app, "enter_main_menu", None)
        if enter is not None:
            enter()
        return True
