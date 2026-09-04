from kivy.uix.boxlayout import BoxLayout
from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line
from widgets.labeled_image import LabeledImage
from widgets.ui_style import UIStyle

from screens.base.base_screen import BaseScreen


class MatchGameScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False

    def start_with_config(self, config: dict, previous_screen: str):
        self.game_config = config
        self.set_previous(previous_screen)
        self.round_running = False

        app = App.get_running_app()
        self.service = app.get_service(config["relation_key"], "match")
        self.service.reset()

    def on_pre_enter(self):
        if self.game_config:
            Clock.schedule_once(self._start_round, 0)

    def on_leave(self):
        self.round_running = False

    def _start_round(self, *_):
        if self.round_running:
            return
        self.round_running = True

        if not self.game_config or not self.service:
            return

        self.clear_widgets()
        app = App.get_running_app()

        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]
        options_count = self.game_config.get("options_count", 3)

        round_data = self.service.new_round(options_count=options_count)

        if round_data is None:
            app.go_back()
            return

        self.current_entity = round_data["entity"]
        self.correct_option = round_data["correct"]
        self.options = round_data["options"]

        layout = BoxLayout(
            orientation="vertical",
            padding=UIStyle.PADDING_MD,
            spacing=UIStyle.SPACING_MD
        )

        entity_data = app.get_entities(entity_type)[self.current_entity]

        layout.add_widget(LabeledImage(
            source=entity_data["image"],
            label=entity_data["krl"],
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.5)
        ))

        row = BoxLayout(
            orientation="horizontal",
            spacing=UIStyle.SPACING_LG,
            size_hint=(1, 0.4)
        )
        self.buttons = {}

        for key in self.options:
            opt_data = app.get_entities(option_type)[key]

            btn = LabeledImage(
                source=opt_data["image"],
                label=opt_data["krl"],
                font_size=UIStyle.FONT_LG,
                size_hint=(1, 1)
            )
            btn.bind(on_release=lambda _, k=key: self.check_answer(k))
            row.add_widget(btn)
            self.buttons[key] = btn

        layout.add_widget(row)
        self.add_widget(layout)

    def check_answer(self, chosen_key):
        if not self.round_running:
            return
        if chosen_key == self.correct_option:
            self.highlight(self.correct_option, (0, 1, 0, 1))
            Clock.schedule_once(self._next_round, 0.8)
        else:
            self.highlight(chosen_key, (1, 0, 0, 1))

    def _next_round(self, *_):
        self.round_running = False
        self._start_round()

    def highlight(self, key, color):
        btn = self.buttons[key]
        btn.canvas.before.clear()
        with btn.canvas.before:
            Color(*color)
            Line(rectangle=(btn.x, btn.y, btn.width, btn.height), width=4)
