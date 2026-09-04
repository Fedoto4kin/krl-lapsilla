from kivy.uix.boxlayout import BoxLayout
from kivy.app import App
from kivy.clock import Clock

from widgets.labeled_image import LabeledImage
from widgets.match_option_card import MatchOptionCard
from widgets.ui_style import UIStyle

from screens.base.base_screen import BaseScreen


class MatchGameScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False
        self.input_locked = False
        self.buttons = {}
        self._hold_ev = None

    def start_with_config(self, config: dict, previous_screen: str):
        self.game_config = config
        self.set_previous(previous_screen)
        self.round_running = False
        self.input_locked = False

        app = App.get_running_app()
        self.service = app.get_service(config["relation_key"], "match")
        self.service.reset()

    def on_pre_enter(self):
        if self.game_config:
            Clock.schedule_once(self._start_round, 0)

    def on_leave(self):
        self.round_running = False
        self.input_locked = False
        self._cancel_hold()

    def _cancel_hold(self):
        if self._hold_ev is not None:
            self._hold_ev.cancel()
            self._hold_ev = None

    def _start_round(self, *_):
        if self.round_running:
            return
        self.round_running = True
        self.input_locked = False
        self._cancel_hold()

        if not self.game_config or not self.service:
            return

        self.clear_widgets()
        app = App.get_running_app()

        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]
        options_count = self.game_config.get("options_count", 3)

        round_data = self.service.new_round(options_count=options_count)

        if round_data is None:
            self.round_running = False
            app.go_back()
            return

        self.current_entity = round_data["entity"]
        self.correct_option = round_data["correct"]
        self.options = round_data["options"]
        self.option_type = option_type
        self.entity_type = entity_type

        layout = BoxLayout(
            orientation="vertical",
            padding=UIStyle.PADDING_MD,
            spacing=UIStyle.SPACING_MD
        )

        entity_data = app.get_entities(entity_type)[self.current_entity]

        # Subject (animal) — never flips on feedback
        layout.add_widget(LabeledImage(
            source=entity_data["image"],
            label=entity_data["krl"],
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.5)
        ))
        # TODO: audio on subject tap — undecided

        row = BoxLayout(
            orientation="horizontal",
            spacing=UIStyle.SPACING_LG,
            size_hint=(1, 0.4)
        )
        self.buttons = {}

        for key in self.options:
            opt_data = app.get_entities(option_type)[key]

            card = MatchOptionCard(
                front_image=opt_data["image"],
                front_label=opt_data["krl"],
                option_key=key,
                size_hint=(1, 1)
            )
            card.set_tap_handler(lambda c, k=key: self.check_answer(k))
            row.add_widget(card)
            self.buttons[key] = card

        layout.add_widget(row)
        self.add_widget(layout)

    def check_answer(self, chosen_key):
        if not self.round_running or self.input_locked:
            return

        card = self.buttons[chosen_key]
        if card.is_animating:
            return

        self.input_locked = True
        # TODO: audio — what to play on option tap / verdict still undecided
        app = App.get_running_app()
        audio = getattr(app, "audio", None)
        if audio:
            audio.stop()

        if chosen_key == self.correct_option:
            self._feedback_correct(card)
        else:
            self._feedback_wrong(card, chosen_key)

    def _feedback_correct(self, card: MatchOptionCard):
        def after_enlarge():
            card.show_mark("ok")
            self._hold_ev = Clock.schedule_once(
                self._next_round, UIStyle.MATCH_CORRECT_HOLD
            )

        card.enlarge(on_complete=after_enlarge)

    def _feedback_wrong(self, card: MatchOptionCard, chosen_key: str):
        app = App.get_running_app()
        # Reveal pair of the tapped option (honey → bear), not the correct answer
        partner_id = self.service.partner_of(chosen_key)
        partner_data = app.get_entities(self.entity_type).get(partner_id) if partner_id else None
        if not partner_data:
            card.show_mark("bad")
            self._hold_ev = Clock.schedule_once(
                lambda *_: self._unlock_after_wrong(card), UIStyle.MATCH_WRONG_HOLD
            )
            return

        def after_pulse():
            card.show_mark("bad")
            card.set_back_content(partner_data["image"], partner_data["krl"])
            card.flip_to_back(on_complete=after_reveal)

        def after_reveal():
            self._hold_ev = Clock.schedule_once(
                lambda *_: start_reverse(), UIStyle.MATCH_WRONG_HOLD
            )

        def start_reverse():
            card.flip_to_front(on_complete=lambda: self._unlock_after_wrong(card))

        card.pulse(on_complete=after_pulse)

    def _unlock_after_wrong(self, card: MatchOptionCard):
        card.clear_mark()
        self.input_locked = False

    def _next_round(self, *_):
        self._hold_ev = None
        self.round_running = False
        self.input_locked = False
        self._start_round()
