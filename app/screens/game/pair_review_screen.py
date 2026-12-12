"""Section finale. One screen, three games — the pair is voiced the same way.

- assemble (food): drag the food onto the animal. Nothing is preselected.
- settle (home): drag the animal into its dwelling. Nothing is preselected.
- memory (baby): cards lie face down; only a true family is spoken, in order.

A finished page plays the match confirmation (hyvin … / moločča) before the next round.
"""

import random

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget

from registry import RELATION_MAP
from screens.base.base_screen import BaseScreen
from services.audio_service import (
    audio_folder,
    play_entity_or_skip,
    play_phrase_or_skip,
    play_random_phrase_or_skip,
)
from services.phrases import PRAISE_PHRASES, WRONG_PHRASES
from services.drag_feed_layout import (
    band_layout_ready,
    hit_target_playfield,
    home_rects_in_band,
)
from services.pair_review_service import (
    MODE_ASSEMBLE,
    MODE_MEMORY,
    MODE_SETTLE,
    correct_join_audio_steps,
    join_is_correct,
    page_done_audio_steps,
    memory_deck,
    memory_faces_match,
    memory_first_open_audio_steps,
    memory_second_flip_audio,
    validate_finish_config,
    wrong_join_audio_steps,
)
from widgets.draggable_card import DraggableCard
from widgets.labeled_image import LabeledImage
from widgets.memory_card import MemoryCard
from widgets.ui_style import UIStyle
from widgets.when_sized import call_when_sized


class PairReviewScreen(BaseScreen):
    WRONG_PHRASES = WRONG_PHRASES
    CORRECT_PHRASES = PRAISE_PHRASES
    # A parked picture is small; the same 1.22 as a full slot barely shows.
    PLACED_VOICE_SCALE = 1.7

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_config = None
        self.service = None
        self.round_running = False
        self.input_locked = False
        self._mode = None
        self._animal_order = []
        self._mapping = {}
        self._placed = set()
        self._prompt_animal = None
        self._open_card = None
        self._slot_by_animal = {}
        self._pieces = {}
        self._memory_cards = []
        self._piece_order = []
        self._target_order = []
        self._band = None
        self._targets_band = None
        self._hover_slot = None
        self._playfield = None
        self._prompt_ev = None
        self._entity_folder = "animals"
        self._option_folder = "food"

    def start_with_config(self, config: dict):
        app = App.get_running_app()
        relation_key = config["relation_key"]
        subject_type, related_type = RELATION_MAP[relation_key]
        self._mode = validate_finish_config(config, subject_type, related_type)
        self.game_config = config
        self.round_running = False
        self.input_locked = False
        self.service = app.get_service(relation_key, "pair_review")
        self._apply_audio_filter()
        app.mark_progress_started()

    def _apply_audio_filter(self):
        audio = self._audio()
        if not audio or not self.service or not self.game_config:
            return
        subject_type = self.game_config["entity_type"]
        related_type = self.game_config["option_type"]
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
        if self.game_config and self.service:
            self._start_round()

    def on_leave(self):
        self.round_running = False
        self.input_locked = False
        self._cancel_prompt()
        self.clear_widgets()
        self.hide_next()
        audio = self._audio()
        if audio:
            audio.stop()

    def _audio(self):
        return getattr(App.get_running_app(), "audio", None)

    def _cancel_prompt(self):
        if self._prompt_ev is not None:
            self._prompt_ev.cancel()
            self._prompt_ev = None

    def _has(self, folder, eid):
        audio = self._audio()
        return bool(audio and eid and audio.has(folder, eid))

    def _still_here(self):
        if self.manager is not None and self.manager.current != self.name:
            return False
        return True

    def _start_round(self, *_):
        if self.round_running or not self._still_here():
            return
        if not self.game_config or not self.service:
            return

        self.round_running = True
        self.input_locked = False
        self._cancel_prompt()
        self._animal_order = []
        self._mapping = {}
        self._placed = set()
        self._prompt_animal = None
        self._open_card = None
        self._slot_by_animal = {}
        self._pieces = {}
        self._memory_cards = []
        self._piece_order = []
        self._target_order = []
        self._band = None
        self._targets_band = None
        self._hover_slot = None
        self._playfield = None

        self.clear_widgets()
        self.hide_next()
        audio = self._audio()
        if audio:
            audio.stop()
        if self.get_root_window():
            self.size = Window.size

        batch = self.game_config.get("batch_size", 3)
        round_data = self.service.new_round(batch_size=batch)
        if round_data is None:
            self.round_running = False
            app = App.get_running_app()
            if self.service.rounds_done > 0:
                app.mark_progress_done()
            app.go_back()
            return

        self._animal_order = list(round_data["animals"])
        self._mapping = dict(round_data["mapping"])
        self._entity_folder = audio_folder(self.game_config["entity_type"])
        self._option_folder = audio_folder(self.game_config["option_type"])

        if self._mode == MODE_ASSEMBLE:
            self._build_assemble(round_data)
        elif self._mode == MODE_SETTLE:
            self._build_settle(round_data)
        else:
            self._build_memory(round_data)

    def _entity(self, entity_type, entity_id):
        return App.get_running_app().get_entities(entity_type)[entity_id]

    def _page_root(self):
        """FloatLayout so a parked picture can fly to its partner."""
        playfield = FloatLayout(size_hint=(1, 1))
        self._playfield = playfield
        column = BoxLayout(
            orientation="vertical",
            padding=[
                UIStyle.SAFE_SPACE_SIDE,
                UIStyle.GRID_PADDING_TOP,
                UIStyle.SAFE_SPACE_RIGHT,
                UIStyle.PADDING_MD,
            ],
            spacing=UIStyle.SPACING_MD,
            size_hint=(1, 1),
        )
        playfield.add_widget(column)
        self.add_widget(playfield)
        return column

    def _build_assemble(self, round_data):
        # No spoken prompt: the child drags each food onto its animal (сверху вниз).
        column = self._page_root()
        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]

        self._add_draggables(
            column,
            round_data["options"],
            option_type,
            self._option_folder,
            on_drop=self._on_assemble_drop,
        )
        self._add_targets(
            column,
            self._animal_order,
            entity_type=entity_type,
            folder=self._entity_folder,
            on_release=lambda aid: self._hear_entity(self._entity_folder, aid),
        )

    def _build_settle(self, round_data):
        column = self._page_root()
        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]

        tray_ids = list(round_data["animals"])
        random.shuffle(tray_ids)
        self._add_draggables(
            column,
            tray_ids,
            entity_type,
            self._entity_folder,
            on_drop=self._on_settle_drop,
        )
        self._add_targets(
            column,
            self._animal_order,
            entity_type=option_type,
            folder=self._option_folder,
            entity_id_for=lambda aid: self._mapping[aid],
            on_release=self._on_settle_home,
        )

    def _finish_card_chrome(self):
        """Same padding/label metrics as DraggableCard — equal visual size."""
        return {
            "font_size": UIStyle.CARD_LABEL_FONT,
            "label_height": UIStyle.CARD_LABEL_HEIGHT,
            "spacing": UIStyle.CARD_LABEL_GAP,
            "padding": [
                UIStyle.CARD_PADDING,
                UIStyle.CARD_TOP_PADDING,
                UIStyle.CARD_PADDING,
                UIStyle.CARD_BOTTOM_PADDING,
            ],
        }

    def _add_draggables(self, column, piece_ids, entity_type, folder, on_drop):
        """Pieces live on the playfield; the band only marks their home row."""
        band = Widget(size_hint=(1, UIStyle.FINISH_BAND_Y))
        self._band = band
        self._piece_order = list(piece_ids)
        column.add_widget(band)
        playfield = self._playfield
        for piece_id in piece_ids:
            data = self._entity(entity_type, piece_id)
            card = DraggableCard(
                source=data["image"],
                label=data["krl"],
                option_key=piece_id,
                muted=not self._has(folder, piece_id),
                park_frac=UIStyle.PARK_FRAC_FINISH,
            )
            card.set_handlers(
                on_drop=on_drop,
                on_tap=lambda c, f=folder: self._hear_entity(f, c.option_key),
                on_drag_move=self._on_piece_drag,
            )
            card.attach_playfield(playfield)
            playfield.add_widget(card)
            self._pieces[piece_id] = card
        band.bind(pos=self._sync_piece_homes, size=self._sync_piece_homes)
        playfield.bind(size=self._sync_piece_homes)
        call_when_sized((band, playfield), self._sync_piece_homes)

    def _add_targets(
        self,
        column,
        slot_ids,
        *,
        entity_type,
        folder,
        on_release,
        entity_id_for=None,
    ):
        """Targets on playfield with the same band geometry as top pieces."""
        band = Widget(size_hint=(1, UIStyle.FINISH_BAND_Y))
        self._targets_band = band
        self._target_order = list(slot_ids)
        column.add_widget(band)
        playfield = self._playfield
        chrome = self._finish_card_chrome()
        for slot_id in slot_ids:
            eid = entity_id_for(slot_id) if entity_id_for else slot_id
            data = self._entity(entity_type, eid)
            widget = LabeledImage(
                source=data["image"],
                label=data["krl"],
                muted=not self._has(folder, eid),
                size_hint=(None, None),
                **chrome,
            )
            widget.bind(
                on_release=lambda *_a, sid=slot_id: on_release(sid)
            )
            playfield.add_widget(widget)
            self._slot_by_animal[slot_id] = widget
        band.bind(pos=self._sync_target_homes, size=self._sync_target_homes)
        playfield.bind(size=self._sync_target_homes)
        call_when_sized((band, playfield), self._sync_target_homes)

    def _sync_band_widgets(self, band, order, widgets, *, apply):
        if band is None or not band_layout_ready(band.width, band.height):
            return
        homes = home_rects_in_band(
            band.x,
            band.y,
            band.width,
            band.height,
            count=len(order),
            spacing=float(UIStyle.SPACING_LG),
        )
        if homes is None:
            return
        for item_id, home in zip(order, homes):
            widget = widgets.get(item_id)
            if widget is not None:
                apply(widget, home)

    def _sync_piece_homes(self, *_):
        self._sync_band_widgets(
            self._band,
            self._piece_order,
            self._pieces,
            apply=lambda card, home: card.apply_home(*home),
        )

    def _sync_target_homes(self, *_):
        def _place(widget, home):
            pos, size = home
            widget.pos = pos
            widget.size = size

        self._sync_band_widgets(
            self._targets_band,
            self._target_order,
            self._slot_by_animal,
            apply=_place,
        )

    def _hit_slot(self, card):
        return hit_target_playfield(
            (card.center_x, card.center_y),
            self._slot_by_animal.items(),
        )

    def _on_piece_drag(self, card):
        if not self.round_running or self.input_locked:
            return
        hit = self._hit_slot(card)
        if hit in self._placed:
            hit = None
        self._set_hover(hit)

    def _set_hover(self, animal_id):
        if animal_id == self._hover_slot:
            return
        prev = self._hover_slot
        self._hover_slot = animal_id
        if prev and prev in self._slot_by_animal and prev != animal_id:
            self._slot_by_animal[prev].shrink_image()
        if animal_id and animal_id in self._slot_by_animal:
            self._slot_by_animal[animal_id].enlarge_image(
                scale=UIStyle.MATCH_SUBJECT_ENLARGE_SCALE,
                duration=UIStyle.EXPLORE_ENLARGE_DURATION,
            )

    def _clear_hover(self):
        prev = self._hover_slot
        self._hover_slot = None
        if prev and prev in self._slot_by_animal and prev not in self._placed:
            self._slot_by_animal[prev].shrink_image()

    def _hear_entity(self, folder, entity_id):
        if not self.round_running or self.input_locked:
            return
        self._cancel_prompt()
        self._stop_audio()
        kind = "subject" if folder == self._entity_folder else "related"
        self._play_steps(((kind, entity_id),), None, pulse=True)

    def _build_memory(self, round_data):
        cards = memory_deck(self._animal_order, self._mapping)
        random.shuffle(cards)
        cols = 3 if len(cards) >= 5 else 2
        grid = GridLayout(
            cols=cols,
            spacing=float(UIStyle.MEMORY_GAP),
            padding=UIStyle.memory_grid_padding(),
            size_hint=(1, 1),
        )
        grid.bind(
            size=lambda *_: setattr(grid, "padding", UIStyle.memory_grid_padding())
        )
        entity_type = self.game_config["entity_type"]
        option_type = self.game_config["option_type"]
        for spec in cards:
            if spec["side"] == "subject":
                data = self._entity(entity_type, spec["entity_id"])
            else:
                data = self._entity(option_type, spec["entity_id"])
            card = MemoryCard(
                source=data["image"],
                label=data["krl"],
                size_hint=(1, 1),
            )
            card.meta = spec
            card.set_tap_handler(self._on_memory_card)
            grid.add_widget(card)
            self._memory_cards.append(card)
        self.add_widget(grid)

    def _named_widget(self, kind, entity_id):
        """Picture that should grow while this side of the pair is spoken."""
        if kind not in ("subject", "related") or not entity_id:
            return None
        if self._mode == MODE_MEMORY:
            side = "subject" if kind == "subject" else "related"
            for card in self._memory_cards:
                if (
                    card.meta.get("side") == side
                    and card.meta.get("entity_id") == entity_id
                ):
                    return card
            return None
        if self._mode == MODE_ASSEMBLE:
            if kind == "subject":
                return self._slot_by_animal.get(entity_id)
            return self._pieces.get(entity_id)
        if kind == "subject":
            return self._pieces.get(entity_id)
        for animal_id, related_id in self._mapping.items():
            if related_id == entity_id:
                return self._slot_by_animal.get(animal_id)
        return None

    def _voice_grow(self, widget):
        enlarge = getattr(widget, "enlarge_image", None)
        if enlarge is None:
            return
        scale = UIStyle.MATCH_SUBJECT_ENLARGE_SCALE
        if getattr(widget, "placed", False):
            scale = self.PLACED_VOICE_SCALE
        enlarge(
            scale=scale,
            duration=UIStyle.MATCH_SUBJECT_ENLARGE_DURATION,
        )

    def _voice_shrink(self, widget):
        shrink = getattr(widget, "shrink_image", None)
        if shrink is None:
            return
        shrink(duration=UIStyle.MATCH_SUBJECT_ENLARGE_DURATION)

    def _play_steps(self, steps, on_complete, pulse=False):
        queue = list(steps)

        def run(index):
            if not self.round_running:
                return
            if index >= len(queue):
                if on_complete:
                    on_complete()
                return
            kind, eid = queue[index]

            def nxt(*_args, index=index):
                run(index + 1)

            widget = (
                self._named_widget(kind, eid)
                if pulse and kind in ("subject", "related")
                else None
            )

            def after_word(*_args):
                if widget is not None:
                    self._voice_shrink(widget)
                nxt()

            if widget is not None:
                self._voice_grow(widget)
            done = after_word if widget is not None else nxt
            if kind == "wrong_phrase":
                self._play_wrong(nxt)
            elif kind == "praise":
                self._play_praise(nxt)
            elif kind == "phrase":
                self._play_named_phrase(eid, nxt)
            elif kind == "subject":
                self._play_id(self._entity_folder, eid, done)
            elif kind == "related":
                self._play_id(self._option_folder, eid, done)
            else:
                nxt()

        run(0)

    def _phrase_done(self, on_complete):
        def done(*_):
            if self.round_running and on_complete:
                on_complete()

        return done

    def _play_id(self, folder, eid, on_complete):
        play_entity_or_skip(
            self._audio(), folder, eid, self._phrase_done(on_complete)
        )

    def _play_praise(self, on_complete):
        play_random_phrase_or_skip(
            self._audio(),
            self.CORRECT_PHRASES,
            self._phrase_done(on_complete),
        )

    def _play_named_phrase(self, phrase_id, on_complete):
        play_phrase_or_skip(
            self._audio(), phrase_id, self._phrase_done(on_complete)
        )

    def _play_wrong(self, on_complete):
        play_random_phrase_or_skip(
            self._audio(),
            self.WRONG_PHRASES,
            self._phrase_done(on_complete),
        )

    def _unlock(self):
        if self.round_running:
            self.input_locked = False

    def _reject_drop(self, card, on_complete):
        """Snap the piece home. A false pair is only the soft phrase."""
        self.input_locked = True
        self._cancel_prompt()
        self._stop_audio()

        def after_phrase():
            if not self.round_running:
                return
            card.snap_home(on_complete=on_complete)

        self._play_steps(wrong_join_audio_steps(), after_phrase)

    # --- food: drag the food onto the animal --------------------------------

    def _on_assemble_drop(self, card):
        hit = self._hit_slot(card)
        self._clear_hover()
        if (
            not self.round_running
            or self.input_locked
            or card.placed
            or hit is None
            or hit in self._placed
        ):
            card.snap_home()
            return
        if join_is_correct(self._mapping, hit, card.option_key):
            self._accept_assemble(hit, card.option_key, card)
        else:
            self._reject_drop(card, self._unlock)

    def _accept_assemble(self, animal_id, option_id, card):
        self.input_locked = True
        self._stop_audio()
        slot = self._slot_by_animal[animal_id]
        # Drop handler already cleared hover; keep unscaled bounds for park_at.
        self._clear_hover()

        def after_park():
            if not self.round_running:
                return
            self._placed.add(animal_id)
            self._play_steps(
                correct_join_audio_steps(animal_id, option_id),
                self._after_assemble_pair,
                pulse=True,
            )

        card.park_at(slot, on_complete=after_park)

    def _after_assemble_pair(self):
        if not self.round_running:
            return
        if len(self._placed) >= len(self._animal_order):
            self._finish_page()
        else:
            self.input_locked = False

    # --- home: drag a dweller into a house ----------------------------------

    def _stop_audio(self):
        audio = self._audio()
        if audio:
            audio.stop()

    def _on_settle_home(self, animal_id):
        """A tap hears that house. It does not become the required target."""
        if not self.round_running or self.input_locked or animal_id in self._placed:
            return
        self._hear_entity(self._option_folder, self._mapping[animal_id])

    def _on_settle_drop(self, card):
        hit = self._hit_slot(card)
        self._clear_hover()
        if (
            not self.round_running
            or self.input_locked
            or card.placed
            or hit is None
            or hit in self._placed
        ):
            card.snap_home()
            return
        self._stop_audio()
        if card.option_key == hit:
            self._accept_settle(hit, card)
        else:
            self._reject_drop(card, self._unlock)

    def _accept_settle(self, animal_id, card):
        self.input_locked = True
        slot = self._slot_by_animal[animal_id]
        related_id = self._mapping[animal_id]
        # Drop handler already cleared hover; keep unscaled bounds for park_at.
        self._clear_hover()

        def after_park():
            if not self.round_running:
                return
            self._placed.add(animal_id)
            self._play_steps(
                correct_join_audio_steps(animal_id, related_id),
                self._advance_settle,
                pulse=True,
            )

        card.park_at(slot, on_complete=after_park)

    def _advance_settle(self):
        if not self.round_running:
            return
        if len(self._placed) >= len(self._animal_order):
            self._finish_page()
        else:
            self.input_locked = False

    # --- baby: find the family ----------------------------------------------

    def _on_memory_card(self, card):
        if not self.round_running or self.input_locked or card.locked:
            return
        if card is self._open_card:
            return
        if self._open_card is None:
            self.input_locked = True
            self._open_card = card

            def after_flip():
                self._play_steps(
                    memory_first_open_audio_steps(card.meta),
                    self._unlock,
                    pulse=True,
                )

            card.flip_up(on_complete=after_flip)
            return

        self.input_locked = True
        first = self._open_card
        card.flip_up(on_complete=lambda: self._resolve_memory(first, card))

    def _resolve_memory(self, first, second):
        if not self.round_running:
            return
        steps = memory_second_flip_audio(first.meta, second.meta, self._mapping)
        matched = memory_faces_match(first.meta, second.meta)

        def after_audio():
            if not self.round_running:
                return
            if matched:
                # locked blocks taps; do not set disabled — it cleared the word.
                first.locked = True
                second.locked = True
                first.keep_face_visible()
                second.keep_face_visible()
                self._placed.add(first.meta["animal"])
                self._open_card = None
                if len(self._placed) >= len(self._animal_order):
                    self._finish_page()
                else:
                    self.input_locked = False
            else:
                def reopen():
                    self._open_card = None
                    self._unlock()

                first.flip_down(on_complete=lambda: second.flip_down(on_complete=reopen))

        self._play_steps(steps, after_audio, pulse=True)

    def _finish_page(self):
        """Match confirmation, then next page — or Next arrow for memory."""
        if not self.round_running:
            return
        self.input_locked = True
        if self._mode == MODE_MEMORY:
            after = self._offer_memory_next
        elif not self._has_more_pages():
            after = self._leave_after_hold
        else:
            after = self._next_round
        self._play_steps(page_done_audio_steps(), after)

    def _leave_after_hold(self, *_):
        """Last assemble/settle page: tap Next or wait, then the map."""
        if not self.round_running:
            return
        self.offer_next(self._next_round, auto_after=UIStyle.AUTO_LEAVE_HOLD)

    def _has_more_pages(self):
        pages = getattr(self.service, "_pages", None) or []
        return self.service.rounds_done < len(pages)

    def _offer_memory_next(self, *_):
        """Baby finale: wait for the Next arrow (like explore), do not auto-leave."""
        if not self.round_running:
            return
        app = App.get_running_app()
        if self._has_more_pages():
            self.offer_next(self._next_round, auto_after=UIStyle.AUTO_LEAVE_HOLD)
            return
        app.mark_progress_done()

        def leave(*_):
            self.round_running = False
            self.hide_next()
            app.go_back()

        self.offer_next(leave, auto_after=UIStyle.AUTO_LEAVE_HOLD)

    def _next_round(self, *_):
        self.round_running = False
        self.input_locked = False
        self.hide_next()
        self._start_round()
