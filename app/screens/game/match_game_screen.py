from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp

from registry import RELATION_MAP
from services.audio_service import audio_folder
from widgets.comic_bubble import ComicBubble
from widgets.labeled_image import LabeledImage
from widgets.match_option_card import MatchOptionCard
from widgets.ui_style import UIStyle

from screens.base.base_screen import BaseScreen


class MatchGameScreen(BaseScreen):
    CORRECT_PHRASES = ("hyvin", "ka", "da", "verno", "oigie", "toži", "molocca")
    WRONG_PHRASES = ("ei", "valehuš")
    # Prototype off until polish (see docs/BACKLOG.md — comic feedback bubble)
    SHOW_FEEDBACK_BUBBLE = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False
        self.input_locked = False
        self.buttons = {}
        self.subject_widget = None
        self._playfield = None
        self._bubble = None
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
        self._hide_bubble()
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
            padding=UIStyle.PADDING_MD,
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

        row = BoxLayout(
            orientation="horizontal",
            spacing=UIStyle.SPACING_LG,
            size_hint=(1, 0.4)
        )
        self.buttons = {}

        for key in self.options:
            opt_data = app.get_entities(option_type)[key]
            opt_muted = not self._has(self._option_folder, key)

            card = MatchOptionCard(
                front_image=opt_data["image"],
                front_label=opt_data["krl"],
                option_key=key,
                muted=opt_muted,
                size_hint=(1, 1)
            )
            card.set_tap_handler(lambda c, k=key: self.check_answer(k))
            row.add_widget(card)
            self.buttons[key] = card

        layout.add_widget(row)
        root.add_widget(layout)

        # Beside the subject (as in the mock), tail toward the illustration
        self._bubble = ComicBubble(size=(dp(170), dp(90)))
        root.add_widget(self._bubble)
        root.bind(pos=self._place_bubble, size=self._place_bubble)
        self.add_widget(root)
        Clock.schedule_once(self._place_bubble, 0)
        # Next frame: paint normal size first, then normal → big → normal
        self.input_locked = True
        Clock.schedule_once(self._announce_subject, 0)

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
            audio = self._audio()
            if audio and self._has(self._entity_folder, self.current_entity):
                audio.play_entity(
                    self._entity_folder,
                    self.current_entity,
                    on_complete=after_audio,
                )
            else:
                Clock.schedule_once(after_audio, 0.45)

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
        # Wrong: reaction only. Correct: reaction, then the answer word.
        if chosen_key == self.correct_option:
            self._spoken_answer = chosen_key
            self._feedback_correct(card)
        else:
            self._feedback_wrong(card, chosen_key)

    def _place_bubble(self, *_):
        """Tail tip against the right page edge; body sits just inside."""
        bubble = self._bubble
        if bubble is None or not bubble.parent:
            return
        parent = bubble.parent
        # Tip is at bubble.right — flush with the screen/page edge
        bubble.x = parent.right - bubble.width
        bubble.y = parent.y + parent.height * 0.58 - bubble.height * 0.5

    def _show_bubble(self, phrase_id: str, kind: str):
        if not self.SHOW_FEEDBACK_BUBBLE:
            return
        if self._bubble is not None:
            self._place_bubble()
            self._bubble.show(phrase_id, kind=kind)

    def _hide_bubble(self, on_complete=None):
        if self._bubble is None or self._bubble.opacity <= 0.01:
            if on_complete:
                on_complete()
            return
        self._bubble.hide(on_complete=on_complete)

    def _feedback_correct(self, card: MatchOptionCard):
        """Mark → praise → park beside subject (as in drag) → answer word."""
        card.show_mark("ok")

        def after_phrase():
            self._hide_bubble()
            subject = self.subject_widget
            playfield = self._playfield
            if subject is not None and playfield is not None:
                card.park_at(
                    subject,
                    playfield,
                    on_complete=self._play_answer_then_next,
                )
            else:
                self._play_answer_then_next()

        audio = self._audio()
        if audio and audio.available_phrases(self.CORRECT_PHRASES):
            chosen = audio.play_random_phrase(
                self.CORRECT_PHRASES, on_complete=after_phrase
            )
            if chosen:
                self._show_bubble(chosen, "ok")
        else:
            after_phrase()

    def _play_answer_then_next(self):
        """After correct reaction: speak the answer word, then next round."""
        audio = self._audio()
        answer_id = getattr(self, "_spoken_answer", None) or self.correct_option

        def go_next(*_):
            self._hold_ev = Clock.schedule_once(self._next_round, 0.25)

        if audio and self._has(self._option_folder, answer_id):
            audio.play_entity(
                self._option_folder, answer_id, on_complete=go_next
            )
        else:
            self._hold_ev = Clock.schedule_once(
                self._next_round, UIStyle.MATCH_CORRECT_HOLD
            )

    def _feedback_wrong(self, card: MatchOptionCard, chosen_key: str):
        """Mark → reaction → (flip reveal partner if known)."""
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
        """Wrong-answer pool: ei / valehuš (never moločča)."""
        audio = self._audio()

        def after_phrase():
            self._hide_bubble()
            self._hold_ev = Clock.schedule_once(
                lambda *_: then_cb(), 0.25
            )

        if audio and audio.available_phrases(self.WRONG_PHRASES):
            chosen = audio.play_random_phrase(
                self.WRONG_PHRASES, on_complete=after_phrase
            )
            if chosen:
                self._show_bubble(chosen, "bad")
        else:
            self._hold_ev = Clock.schedule_once(lambda *_: then_cb(), min_hold)

    def _unlock_after_wrong(self, card: MatchOptionCard):
        card.clear_mark()
        self.input_locked = False

    def _next_round(self, *_):
        self._hold_ev = None
        self._hide_bubble()
        self.round_running = False
        self.input_locked = False
        self._start_round()
