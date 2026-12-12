from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.app import App
from kivy.clock import Clock

from registry import RELATION_MAP
from services.audio_service import (
    audio_folder,
    play_entity_or_skip,
    play_random_phrase_or_skip,
)
from services.phrases import PRAISE_PHRASES, WRONG_PHRASES
from widgets.labeled_image import LabeledImage
from widgets.match_option_card import MatchOptionCard
from widgets.ui_style import UIStyle

from screens.base.base_screen import BaseScreen


class MatchGameScreen(BaseScreen):
    CORRECT_PHRASES = PRAISE_PHRASES
    WRONG_PHRASES = WRONG_PHRASES

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False
        self.input_locked = False
        self.buttons = {}
        self.subject_widget = None
        self._playfield = None
        self._hold_ev = None

    def start_with_config(self, config: dict):
        self.game_config = config
        self.round_running = False
        self.input_locked = False

        app = App.get_running_app()
        self.service = app.get_service(
            config["relation_key"],
            "match",
            entity_type=config["entity_type"],
            option_type=config["option_type"],
        )
        self._apply_audio_filter()
        app.mark_progress_started()

    def _apply_audio_filter(self):
        """Drop rounds/options where either side of the relation lacks a clip."""
        audio = self._audio()
        if not audio or not self.service or not self.game_config:
            return
        subject_type, related_type = RELATION_MAP[self.game_config["relation_key"]]
        subj_folder = audio_folder(subject_type)
        rel_folder = audio_folder(related_type)
        self.service.filter_voiced(
            has_subject=lambda eid, f=subj_folder: audio.has(f, eid),
            has_related=lambda eid, f=rel_folder: audio.has(f, eid),
        )

    def on_pre_enter(self):
        # Clear before the transition paints, or the previous round flashes.
        self.clear_widgets()
        self.hide_next()
        if self.game_config:
            self._start_round()

    def on_leave(self):
        self.round_running = False
        self.input_locked = False
        self._cancel_hold()
        self.clear_widgets()
        self.hide_next()
        audio = self._audio()
        if audio:
            audio.stop()

    def _audio(self):
        return getattr(App.get_running_app(), "audio", None)

    def _cancel_hold(self):
        if self._hold_ev is not None:
            self._hold_ev.cancel()
            self._hold_ev = None

    def _has(self, folder, eid):
        audio = self._audio()
        return bool(audio and audio.has(folder, eid))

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
        audio = self._audio()
        if audio:
            audio.stop()

        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]
        options_count = self.game_config.get("options_count", 3)

        round_data = self.service.new_round(options_count=options_count)

        if round_data is None:
            self.round_running = False
            # Only complete if at least one round was answered.
            if self.service and self.service.index > 0:
                app.mark_progress_done()
            app.go_back()
            return

        self.current_entity = round_data["entity"]
        self.correct_option = round_data["correct"]
        self.options = round_data["options"]
        self.option_type = option_type
        self.entity_type = entity_type
        self._entity_folder = audio_folder(entity_type)
        self._option_folder = audio_folder(option_type)

        root = FloatLayout(size_hint=(1, 1))
        self._playfield = root
        layout = BoxLayout(
            orientation="vertical",
            padding=[
                UIStyle.SAFE_SPACE_SIDE,
                UIStyle.PADDING_MD,
                UIStyle.SAFE_SPACE_RIGHT,
                UIStyle.PADDING_MD,
            ],
            spacing=UIStyle.SPACING_MD,
            size_hint=(1, 1),
        )

        entity_data = app.get_entities(entity_type)[self.current_entity]
        subject_muted = not self._has(self._entity_folder, self.current_entity)

        subject = LabeledImage(
            source=entity_data["image"],
            label=entity_data["krl"],
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.5),
            muted=subject_muted,
        )
        subject.bind(on_release=lambda *_: self._play_subject())
        self.subject_widget = subject
        layout.add_widget(subject)

        # Options band = original 0.4 strip; cards narrower than tall vs full-bleed.
        options_band = FloatLayout(size_hint=(1, 0.4))
        row = BoxLayout(
            orientation="horizontal",
            spacing=float(UIStyle.SPACING_LG),
            size_hint=(None, None),
            size=(0, 0),
        )
        options_band.add_widget(row)
        self._options_band = options_band
        self._options_row = row
        self.buttons = {}

        for key in self.options:
            opt_data = app.get_entities(option_type)[key]
            opt_muted = not self._has(self._option_folder, key)

            card = MatchOptionCard(
                front_image=opt_data["image"],
                front_label=opt_data["krl"],
                option_key=key,
                muted=opt_muted,
                size_hint=(None, None),
                size=(0, 0),
            )
            card.set_tap_handler(lambda c, k=key: self.check_answer(k))
            row.add_widget(card)
            self.buttons[key] = card

        options_band.bind(pos=self._sync_option_cards, size=self._sync_option_cards)
        layout.add_widget(options_band)
        root.add_widget(layout)
        self.add_widget(root)
        Clock.schedule_once(self._sync_option_cards, 0)
        # Next frame: paint normal size first, then normal → big → normal
        self.input_locked = True
        Clock.schedule_once(self._announce_subject, 0)

    def _sync_option_cards(self, *_):
        band = getattr(self, "_options_band", None)
        row = getattr(self, "_options_row", None)
        if band is None or row is None or not self.buttons:
            return
        n = len(self.buttons)
        band_w = float(band.width)
        band_h = float(band.height)
        if band_w <= 0 or band_h <= 0 or n <= 0:
            return
        gap = float(UIStyle.SPACING_LG)
        # Full-bleed slot, then scale; width shrinks more → side air, height kept.
        full_w = (band_w - (n - 1) * gap) / float(n)
        card_w = full_w * float(UIStyle.MATCH_OPTIONS_WIDTH_SCALE)
        card_h = band_h * float(UIStyle.MATCH_OPTIONS_HEIGHT_SCALE)
        if card_w <= 0 or card_h <= 0:
            return
        row.spacing = gap
        row.size = (n * card_w + (n - 1) * gap, card_h)
        # FloatLayout under Screen uses baked absolute pos (include band.x/y),
        # same playfield-space model as drag_feed homes — do not switch to local 0.
        row.pos = (
            band.x + (band_w - row.width) * 0.5,
            band.y + (band_h - row.height) * 0.5,
        )
        for card in self.buttons.values():
            card.size = (card_w, card_h)

    def _announce_subject(self, *_):
        """Cycle: normal → enlarge while name plays → shrink back."""
        subject = getattr(self, "subject_widget", None)
        if subject is None or not self.round_running:
            return

        self.input_locked = True
        subject.image_scale = 1.0

        def unlock():
            if self.round_running:
                self.input_locked = False

        def after_audio(*_):
            subject.shrink_image(
                on_complete=unlock,
                duration=UIStyle.MATCH_SUBJECT_ENLARGE_DURATION,
            )

        def begin(*_):
            subject.enlarge_image(
                scale=UIStyle.MATCH_SUBJECT_ENLARGE_SCALE,
                duration=UIStyle.MATCH_SUBJECT_ENLARGE_DURATION,
            )
            play_entity_or_skip(
                self._audio(),
                self._entity_folder,
                self.current_entity,
                after_audio,
                skip=0.45,
            )

        # Brief beat at normal size so the grow is visible
        Clock.schedule_once(begin, 0.08)

    def _play_subject(self):
        if not self.round_running or self.input_locked:
            return
        if not self._has(self._entity_folder, self.current_entity):
            return
        audio = self._audio()
        if audio:
            audio.play_entity(self._entity_folder, self.current_entity)

    def check_answer(self, chosen_key):
        if not self.round_running or self.input_locked:
            return

        card = self.buttons[chosen_key]
        if card.is_animating:
            return

        self.input_locked = True
        # Wrong: "нет" at once, never the card name.
        # Correct: enlarge illustration → card name → praise (stay enlarged; no fly).
        if chosen_key == self.correct_option:
            self._spoken_answer = chosen_key
            self._feedback_correct(card)
        else:
            self._feedback_wrong(card, chosen_key)

    def _feedback_correct(self, card: MatchOptionCard):
        """Mark → enlarge drawing → card name (keep large) → praise."""
        card.show_mark("ok")
        answer_id = getattr(self, "_spoken_answer", None) or self.correct_option

        def after_name(*_):
            if not self.round_running:
                return
            self._play_praise_then_next()

        def after_enlarge(*_):
            if not self.round_running:
                return
            play_entity_or_skip(
                self._audio(),
                self._option_folder,
                answer_id,
                after_name,
                skip=0.35,
            )

        card.enlarge_image(
            on_complete=after_enlarge,
            scale=UIStyle.MATCH_SUBJECT_ENLARGE_SCALE,
            duration=UIStyle.MATCH_SUBJECT_ENLARGE_DURATION,
        )

    def _play_praise_then_next(self, *_):
        """Praise after correct enlarge, then the next round."""
        if not self.round_running:
            return

        def go_next(*_):
            if not self.round_running:
                return
            if self._is_last_round():
                self.offer_next(
                    self._next_round, auto_after=UIStyle.AUTO_LEAVE_HOLD
                )
                return
            self._hold_ev = Clock.schedule_once(self._next_round, 0.25)

        play_random_phrase_or_skip(
            self._audio(), self.CORRECT_PHRASES, go_next, skip=0
        )

    def _is_last_round(self):
        service = self.service
        if service is None:
            return False
        sequence = getattr(service, "sequence", None) or []
        return bool(sequence) and service.index >= len(sequence)

    def _feedback_wrong(self, card: MatchOptionCard, chosen_key: str):
        """Mark → "нет" at once → flip to the partner of the chosen card."""
        app = App.get_running_app()
        partner_id = self.service.counterpart_for_wrong(chosen_key)
        partner_data = (
            app.get_entities(self.entity_type).get(partner_id)
            if partner_id
            else None
        )
        card.show_mark("bad")

        if not partner_data:
            def after_wrong_phrase():
                self._hold_ev = Clock.schedule_once(
                    lambda *_: self._unlock_after_wrong(card),
                    0.25,
                )

            self._play_wrong_phrase_then(
                after_wrong_phrase,
                UIStyle.MATCH_WRONG_HOLD,
            )
            return

        partner_muted = not self._has(self._entity_folder, partner_id)

        def after_phrase():
            card.set_back_content(
                partner_data["image"], partner_data["krl"], muted=partner_muted
            )
            card.flip_to_back(on_complete=after_reveal)

        def after_reveal():
            self._hold_ev = Clock.schedule_once(
                lambda *_: start_reverse(), UIStyle.MATCH_WRONG_HOLD
            )

        def start_reverse():
            card.flip_to_front(on_complete=lambda: self._unlock_after_wrong(card))

        self._play_wrong_phrase_then(after_phrase, UIStyle.MATCH_WRONG_HOLD)

    def _play_wrong_phrase_then(self, then_cb, min_hold):
        """Wrong-answer pool: ei / valehuš / hairahuš (never moločča)."""
        audio = self._audio()

        def after_phrase():
            self._hold_ev = Clock.schedule_once(
                lambda *_: then_cb(), 0.25
            )

        if audio and audio.available_phrases(self.WRONG_PHRASES):
            audio.play_random_phrase(
                self.WRONG_PHRASES, on_complete=after_phrase
            )
        else:
            self._hold_ev = Clock.schedule_once(lambda *_: then_cb(), min_hold)

    def _unlock_after_wrong(self, card: MatchOptionCard):
        card.clear_mark()
        self.input_locked = False

    def _next_round(self, *_):
        self._hold_ev = None
        self.round_running = False
        self.input_locked = False
        self._start_round()
