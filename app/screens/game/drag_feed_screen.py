from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from registry import RELATION_MAP
from services.audio_service import audio_folder, play_random_phrase_or_skip
from services.phrases import PRAISE_PHRASES, WRONG_PHRASES
from services.drag_feed_layout import (
    band_layout_ready,
    hit_target_playfield,
    home_rects_in_band,
    widget_playfield_rect,
)
from services.drag_feed_service import (
    DIRECTION_RELATED_ONTO_SUBJECT,
    VOICE_CORRECT_OPTION_WORD,
    correct_drop_audio_steps,
)
from widgets.draggable_card import DraggableCard
from widgets.labeled_image import LabeledImage
from widgets.ui_style import UIStyle
from widgets.when_sized import call_when_sized

from screens.base.base_screen import BaseScreen

# Set True to draw target AABB outlines while debugging hits.
DEBUG_HITS = False


class DragFeedScreen(BaseScreen):
    CORRECT_PHRASES = PRAISE_PHRASES
    WRONG_PHRASES = WRONG_PHRASES

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False
        self.input_locked = False
        self._hold_ev = None
        self._playfield = None
        self._targets = {}
        self._fed = set()
        self._mapping = {}
        self._food_cards = {}
        self._food_order = []
        self._foods_band = None
        self._hover_animal = None
        self._hit_debug = []
        self._entity_folder = "animals"
        self._option_folder = "food"

    def start_with_config(self, config: dict):
        self.game_config = config
        self.round_running = False
        self.input_locked = False
        app = App.get_running_app()
        self.service = app.get_service(config["relation_key"], "drag_feed")
        self._apply_audio_filter()
        app.mark_progress_started()

    def _apply_audio_filter(self):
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
        if self.get_root_window():
            self.size = Window.size
        # Clear before the transition paints, or the previous round flashes.
        self.clear_widgets()
        self.hide_next()
        if self.game_config:
            self._start_round()

    def on_leave(self):
        self.round_running = False
        self.input_locked = False
        self._cancel_hold()
        self._clear_hover()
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
        self._fed = set()
        self._targets = {}
        self._food_cards = {}
        self._food_order = []
        self._mapping = {}
        self._playfield = None
        self._foods_band = None
        self._hit_debug = []
        self._clear_hover()

        if not self.game_config or not self.service:
            return

        self.clear_widgets()
        app = App.get_running_app()
        audio = self._audio()
        if audio:
            audio.stop()

        if self.get_root_window():
            self.size = Window.size

        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]
        targets_count = self.game_config.get("targets_count", 2)
        draggables_count = self.game_config.get("draggables_count", 3)
        direction = self.game_config.get(
            "direction", DIRECTION_RELATED_ONTO_SUBJECT
        )

        round_data = self.service.new_round(
            targets_count=targets_count,
            draggables_count=draggables_count,
            direction=direction,
        )
        if round_data is None:
            self.round_running = False
            if self.service and getattr(self.service, "_rounds_done", 0) > 0:
                app.mark_progress_done()
            app.go_back()
            return

        self._mapping = dict(round_data["mapping"])
        self._entity_folder = audio_folder(entity_type)
        self._option_folder = audio_folder(option_type)

        playfield = FloatLayout(size_hint=(1, 1))
        self._playfield = playfield

        column = BoxLayout(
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

        # Top: draggables; bottom: targets. Больше карточек в ряду → ниже полоса
        # (еда: мелкий верх из 3; жилище: мелкий низ из 3, крупный верх из 2).
        n_top = len(round_data["foods"])
        n_bottom = len(round_data["targets"])
        top_h = (
            UIStyle.DRAG_BAND_MINOR
            if n_top > n_bottom
            else UIStyle.DRAG_BAND_MAJOR
        )
        bottom_h = (
            UIStyle.DRAG_BAND_MINOR
            if n_bottom > n_top
            else UIStyle.DRAG_BAND_MAJOR
        )

        # Marker band only — no per-food slots (avoids BoxLayout/to_window traps)
        foods_band = Widget(size_hint=(1, top_h))
        self._foods_band = foods_band
        column.add_widget(foods_band)

        targets_row = BoxLayout(
            orientation="horizontal",
            spacing=UIStyle.SPACING_LG,
            size_hint=(1, bottom_h),
        )
        for animal_id in round_data["targets"]:
            data = app.get_entities(entity_type)[animal_id]
            muted = not self._has(self._entity_folder, animal_id)
            widget = LabeledImage(
                source=data["image"],
                label=data["krl"],
                font_size=UIStyle.FONT_LG,
                muted=muted,
                size_hint=(1, 1),
            )
            widget.bind(
                on_release=lambda *_a, aid=animal_id: self._play_entity(
                    self._entity_folder, aid
                )
            )
            targets_row.add_widget(widget)
            self._targets[animal_id] = widget

        column.add_widget(targets_row)
        playfield.add_widget(column)

        foods = round_data["foods"]
        self._food_order = list(foods)
        for food_id in foods:
            data = app.get_entities(option_type)[food_id]
            muted = not self._has(self._option_folder, food_id)
            card = DraggableCard(
                source=data["image"],
                label=data["krl"],
                option_key=food_id,
                muted=muted,
            )
            card.set_handlers(
                on_drop=self._on_food_drop,
                on_tap=lambda c, fid=food_id: self._play_entity(
                    self._option_folder, fid
                ),
                on_drag_move=self._on_food_drag,
            )
            card.attach_playfield(playfield)
            playfield.add_widget(card)
            self._food_cards[food_id] = card

        foods_band.bind(pos=self._sync_all_homes, size=self._sync_all_homes)
        playfield.bind(size=self._sync_all_homes)
        self.add_widget(playfield)

        call_when_sized((foods_band, playfield), self._sync_all_homes)
        if DEBUG_HITS:
            Clock.schedule_once(self._draw_hit_debug, 0.25)

    def _sync_all_homes(self, *_):
        band = self._foods_band
        pf = self._playfield
        if band is None or pf is None:
            return
        if not band_layout_ready(band.width, band.height):
            return
        # foods_band.pos is already in playfield space (BoxLayout under playfield)
        homes = home_rects_in_band(
            band.x,
            band.y,
            band.width,
            band.height,
            count=len(self._food_order),
            spacing=float(UIStyle.SPACING_LG),
        )
        if homes is None:
            return
        for food_id, home in zip(self._food_order, homes):
            card = self._food_cards.get(food_id)
            if card is not None:
                card.apply_home(*home)

    def _draw_hit_debug(self, *_):
        pf = self._playfield
        if pf is None:
            return
        for instr in self._hit_debug:
            if instr in pf.canvas.after.children:
                pf.canvas.after.remove(instr)
        self._hit_debug = []
        with pf.canvas.after:
            for widget in self._targets.values():
                lx, ly, w, h = widget_playfield_rect(widget)
                Color(1, 0.4, 0, 0.85)
                line = Line(rectangle=(lx, ly, w, h), width=1.2)
                self._hit_debug.append(line)

    def _play_entity(self, folder, eid):
        if not self.round_running or self.input_locked:
            return
        if not self._has(folder, eid):
            return
        audio = self._audio()
        if audio:
            audio.play_entity(folder, eid)

    def _on_food_drag(self, card: DraggableCard):
        if not self.round_running or self.input_locked:
            return
        hit = self._hit_target(card)
        if hit is not None and hit in self._fed:
            hit = None
        self._set_hover(hit)

    def _on_food_drop(self, card: DraggableCard):
        hit_animal = self._hit_target(card)
        if hit_animal is None or hit_animal in self._fed:
            self._clear_hover()

        if not self.round_running or self.input_locked or card.placed:
            card.snap_home()
            return

        if hit_animal is None or hit_animal in self._fed:
            card.snap_home()
            return

        expected = self._mapping.get(hit_animal)
        if card.option_key == expected:
            self._accept_drop(card, hit_animal)
        else:
            self._reject_drop(card)

    def _hit_target(self, card: DraggableCard):
        """Hitbox = full animal card (image + label) in playfield space."""
        return hit_target_playfield(
            (card.center_x, card.center_y),
            self._targets.items(),
        )

    def _set_hover(self, animal_id):
        if animal_id == self._hover_animal:
            return
        prev = self._hover_animal
        self._hover_animal = animal_id
        if prev and prev in self._targets:
            self._targets[prev].shrink_image()
        if animal_id and animal_id in self._targets:
            self._targets[animal_id].enlarge_image(
                scale=UIStyle.EXPLORE_ENLARGE_SCALE,
                duration=UIStyle.EXPLORE_ENLARGE_DURATION,
            )

    def _clear_hover(self):
        if self._hover_animal and self._hover_animal in self._targets:
            self._targets[self._hover_animal].shrink_image()
        self._hover_animal = None

    def _accept_drop(self, card: DraggableCard, animal_id: str):
        self.input_locked = True
        card.placed = True
        self._fed.add(animal_id)
        target = self._targets[animal_id]

        def after_park():
            self._clear_hover()
            self._feedback_correct_piece(card)

        card.park_at(target, on_complete=after_park)

    def _feedback_correct_piece(self, _card: DraggableCard):
        audio = self._audio()
        steps = correct_drop_audio_steps(
            voice_option_word=VOICE_CORRECT_OPTION_WORD
        )

        def after_audio(*_):
            if len(self._fed) >= len(self._mapping):
                self._round_complete()
            else:
                self.input_locked = False

        # Contract: drag-feed steps == ("praise",) — no option_word (unlike match).
        if "praise" in steps:
            play_random_phrase_or_skip(
                audio, self.CORRECT_PHRASES, after_audio, skip=0
            )
        else:
            after_audio()

    def _reject_drop(self, card: DraggableCard):
        self.input_locked = True
        audio = self._audio()
        self._clear_hover()

        def unlock(*_):
            self.input_locked = False

        def after_phrase(*_):
            card.snap_home(on_complete=unlock)

        play_random_phrase_or_skip(
            audio, self.WRONG_PHRASES, after_phrase, skip=0
        )

    def _round_complete(self):
        self._hold_ev = Clock.schedule_once(
            self._next_round, UIStyle.MATCH_CORRECT_HOLD
        )

    def _next_round(self, *_):
        self._hold_ev = None
        self.round_running = False
        self.input_locked = False
        self._start_round()
