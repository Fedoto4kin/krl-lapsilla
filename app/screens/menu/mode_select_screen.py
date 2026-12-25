"""Pick Journey or Overview after intro on web/android."""

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from core.play_mode import MODE_JOURNEY, MODE_OVERVIEW
from screens.base.base_screen import BaseScreen
from widgets.theme_card import ThemeCard

_MODES = (
    (
        MODE_JOURNEY,
        {
            "title": "Путешествие",
            "subtitle": "",
            "ink": [0.12, 0.52, 0.48, 1],
            "icon_big": "ui/mode_journey.png",
        },
    ),
    (
        MODE_OVERVIEW,
        {
            "title": "Обзор",
            "subtitle": "",
            "ink": [0.20, 0.42, 0.78, 1],
            "icon_big": "ui/mode_overview.png",
        },
    ),
)


class ModeSelectScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._row = None
        self._cards = []

    def on_enter(self):
        app = App.get_running_app()
        switching = bool(getattr(app, "play_mode", None))
        self._back_btn.opacity = 1 if switching else 0
        self._back_btn.disabled = not switching
        if self._row is None:
            self._build()

    def _build(self):
        self._row = BoxLayout(
            orientation="horizontal",
            spacing=0,
            size_hint=(0.92, 0.72),
            pos_hint={"center_x": 0.5, "center_y": 0.48},
        )
        for mode, item in _MODES:
            slot = BoxLayout(
                orientation="vertical",
                size_hint=(0.5, 1),
                padding=[dp(12), dp(8), dp(12), dp(8)],
            )
            card = ThemeCard(size_hint=(1, 1))
            card.set_item(item)
            card.focused = True
            card.bind(on_release=lambda _card, chosen=mode: self._pick(chosen))
            slot.add_widget(card)
            self._row.add_widget(slot)
            self._cards.append(card)
        self.add_widget(self._row)

    def _pick(self, mode: str):
        app = App.get_running_app()
        if app is None:
            return
        switching = bool(getattr(app, "play_mode", None))
        app.set_play_mode(mode)
        if switching:
            app.go_back()
            return
        app.go_to("main_menu")
