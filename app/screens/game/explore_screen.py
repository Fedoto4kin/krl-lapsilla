from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle
from kivy.app import App
from kivy.clock import Clock

from registry import RELATION_MAP
from screens.base.base_screen import BaseScreen
from services.audio_service import (
    AudioService,
    audio_folder,
    play_entity_or_skip,
    skip_playback,
)
from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


class ExploreScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.explore_config = None
        self.flipped_cards = set()
        self.total_count = 0
        self.cards = []
        self.current_open = None
        self._busy = False
        self._pause_ev = None
        self._scroll = None

    def start_with_config(self, config: dict):
        self.explore_config = config

    def on_pre_enter(self):
        # Build before the transition paints — on_enter is too late (old grid flashes).
        if not self.explore_config:
            return
        self._cancel_pause()
        self.clear_widgets()
        self.hide_next()
        self.flipped_cards = set()
        self.cards = []
        self.current_open = None
        self._busy = False
        self._scroll = None
        self._build()
        App.get_running_app().mark_progress_started()

    def on_leave(self):
        self._busy = False
        self._cancel_pause()
        self.clear_widgets()
        self.hide_next()
        app = App.get_running_app()
        audio = getattr(app, "audio", None)
        if audio:
            audio.stop()

    def _cancel_pause(self):
        if self._pause_ev is not None:
            self._pause_ev.cancel()
            self._pause_ev = None

    def _audio(self):
        return getattr(App.get_running_app(), "audio", None)

    def _build(self):
        app = App.get_running_app()
        relation_key = self.explore_config["relation_key"]
        entity_type = self.explore_config.get("entity_type", "animal")
        service = app.get_service(relation_key, "explore")
        pairs = service.get_pairs()

        if relation_key not in RELATION_MAP:
            raise ValueError(f"Unknown relation_key: {relation_key!r}")
        related_type = RELATION_MAP[relation_key][1]

        front_cat = audio_folder(entity_type)
        back_cat = audio_folder(related_type)
        audio = self._audio()

        voiced = []
        muted_pairs = []
        for pair in pairs:
            front_ok = audio.has(front_cat, pair["key"]) if audio else False
            back_ok = audio.has(back_cat, pair["related_key"]) if audio else False
            if front_ok and back_ok:
                voiced.append((pair, False, False))
            else:
                # Dev: still show, but muted and not required for completion
                muted_pairs.append((pair, not front_ok, not back_ok))

        # Playable study set first; muted leftovers at the end for visibility
        display = voiced + muted_pairs
        self.total_count = len(voiced)

        scroll = ScrollView(do_scroll_x=False)
        self._scroll = scroll

        with scroll.canvas.before:
            Color(0.92, 0.92, 0.92, 1)
            self._bg = Rectangle(pos=scroll.pos, size=scroll.size)

        def update_bg(*_):
            self._bg.pos = scroll.pos
            self._bg.size = scroll.size

        scroll.bind(pos=update_bg, size=update_bg)

        cols = 2
        col_gap_frac = UIStyle.CARD_COL_GAP_FRAC
        row_gap_frac = UIStyle.CARD_ROW_GAP_FRAC
        # 2 колонки + (cols-1) зазоров по col_gap_frac × ширины карточки
        col_units = cols + col_gap_frac * (cols - 1)
        host = FloatLayout(size_hint=(1, None))
        grid = GridLayout(
            cols=cols,
            spacing=[0, 0],
            padding=[
                UIStyle.GRID_PADDING_SIDE,
                UIStyle.GRID_PADDING_TOP,
                UIStyle.GRID_PADDING_SIDE,
                UIStyle.GRID_PADDING_SIDE,
            ],
            size_hint=(None, None),
        )

        def sync_grid(*_):
            side_pad = UIStyle.GRID_PADDING_SIDE * 2
            max_w = UIStyle.CARD_WIDTH_MAX * col_units + side_pad
            grid.width = min(host.width, max_w) if host.width else max_w
            usable = max(grid.width - side_pad, 0)
            card_w = usable / col_units if col_units else 0
            card_h = card_w / UIStyle.CARD_ASPECT if card_w else 0
            grid.spacing = [card_w * col_gap_frac, card_h * row_gap_frac]
            grid.height = grid.minimum_height
            host.height = grid.height
            grid.x = host.x + (host.width - grid.width) * 0.5
            grid.y = host.y

        host.bind(pos=sync_grid, size=sync_grid)
        grid.bind(minimum_height=sync_grid)

        for pair, front_muted, back_muted in display:
            incomplete = front_muted or back_muted
            card = FlipCard(
                front_image=pair["data"]["image"],
                front_label=pair["data"]["krl"],
                back_image=pair["related_data"]["image"],
                back_label=pair["related_data"]["krl"],
                front_muted=front_muted,
                back_muted=back_muted,
                size_hint=(1, None),
                height=UIStyle.CARD_HEIGHT,
            )

            def _fit_aspect(c, width, *_):
                if width > 0:
                    c.height = width / UIStyle.CARD_ASPECT

            card.bind(width=_fit_aspect)
            card.meta = {
                "front_id": pair["key"],
                "back_id": pair["related_key"],
                "front_cat": front_cat,
                "back_cat": back_cat,
                "counts_for_progress": not incomplete,
                "front_muted": front_muted,
                "back_muted": back_muted,
            }
            if incomplete:
                card.set_locked(True, opacity=0.75)
            else:
                card.set_tap_handler(self._on_card_tap)
            grid.add_widget(card)
            self.cards.append(card)

        host.add_widget(grid)
        scroll.add_widget(host)
        self.add_widget(scroll)

        if self.total_count == 0:
            # Nothing playable — still allow leaving via Back
            pass

    def _play(self, category, entity_id, on_complete, muted=False):
        if muted:
            skip_playback(on_complete)
            return
        play_entity_or_skip(
            self._audio(),
            category,
            entity_id,
            on_complete,
            skip=AudioService.PLACEHOLDER_DURATION,
        )

    def _on_card_tap(self, card: FlipCard):
        if self._busy or getattr(card, "locked", False):
            return

        self._busy = True
        self._cancel_pause()
        audio = self._audio()
        if audio:
            audio.stop()

        prev = self.current_open
        if prev is not None and prev is not card:
            prev.reset_visual(on_complete=lambda: self._run_sequence(card))
        else:
            self._run_sequence(card)

    def _run_sequence(self, card: FlipCard):
        """Tap: voice starts immediately; enlarge runs in parallel → pause → flip → …"""
        opening = not card.is_flipped
        ready = {"name": False, "enlarge": False}

        def after_first_side():
            if not (ready["name"] and ready["enlarge"]):
                return
            self._pause_ev = Clock.schedule_once(
                lambda *_: do_flip(), UIStyle.EXPLORE_FLIP_PAUSE
            )

        def after_name():
            ready["name"] = True
            after_first_side()

        def after_enlarge():
            ready["enlarge"] = True
            after_first_side()

        def do_flip():
            self._pause_ev = None
            if opening:
                card.flip_to_back(on_complete=after_flip)
            else:
                card.flip_to_front(on_complete=after_flip)

        def after_flip():
            cat = card.meta["back_cat"] if opening else card.meta["front_cat"]
            eid = card.meta["back_id"] if opening else card.meta["front_id"]
            muted = (
                card.meta["back_muted"] if opening else card.meta["front_muted"]
            )
            self._play(cat, eid, on_complete=after_track, muted=muted)

        def after_track():
            card.shrink_image(on_complete=finish)

        def finish():
            if opening:
                self.current_open = card
                if card.meta.get("counts_for_progress", True):
                    self.flipped_cards.add(id(card))
                    card.show_mark("ok")
            else:
                if self.current_open is card:
                    self.current_open = None
            self._busy = False
            self._maybe_show_next()

        # Voice first — do not wait for enlarge to finish
        cat0 = card.meta["front_cat"] if opening else card.meta["back_cat"]
        eid0 = card.meta["front_id"] if opening else card.meta["back_id"]
        muted0 = card.meta["front_muted"] if opening else card.meta["back_muted"]
        self._play(cat0, eid0, on_complete=after_name, muted=muted0)
        card.enlarge_image(on_complete=after_enlarge)

    def _maybe_show_next(self):
        if self.total_count and len(self.flipped_cards) >= self.total_count:
            app = App.get_running_app()
            app.mark_progress_done()

            def leave(*_):
                app.go_back()

            self.show_next(callback=leave)
