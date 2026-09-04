from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle
from kivy.app import App
from kivy.clock import Clock

from screens.base.base_screen import BaseScreen
from widgets.flip_card import FlipCard
from widgets.ui_style import UIStyle


# entity_type from menu config → audio folder name
_AUDIO_FOLDER = {
    "animal": "animals",
    "food": "food",
    "home": "home",
    "baby": "baby",
}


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

    def start_with_config(self, config: dict):
        self.explore_config = config

    def on_enter(self):
        if not self.explore_config:
            return
        self._cancel_pause()
        self.clear_widgets()
        self.hide_next()
        self.flipped_cards = set()
        self.cards = []
        self.current_open = None
        self._busy = False
        self._build()

    def on_leave(self):
        self._busy = False
        self._cancel_pause()
        app = App.get_running_app()
        audio = getattr(app, "audio", None)
        if audio:
            audio.stop()

    def _cancel_pause(self):
        if self._pause_ev is not None:
            self._pause_ev.cancel()
            self._pause_ev = None

    def _build(self):
        app = App.get_running_app()
        relation_key = self.explore_config["relation_key"]
        entity_type = self.explore_config.get("entity_type", "animal")
        service = app.get_service(relation_key, "explore")
        pairs = service.get_pairs()
        self.total_count = len(pairs)

        # Related side folder from RELATION_MAP second type
        related_type = {
            "eats": "food",
            "home": "home",
            "baby": "baby",
        }.get(relation_key, "food")

        front_cat = _AUDIO_FOLDER.get(entity_type, entity_type)
        back_cat = _AUDIO_FOLDER.get(related_type, related_type)

        scroll = ScrollView(do_scroll_x=False)

        with scroll.canvas.before:
            Color(0.92, 0.92, 0.92, 1)
            self._bg = Rectangle(pos=scroll.pos, size=scroll.size)

        def update_bg(*_):
            self._bg.pos = scroll.pos
            self._bg.size = scroll.size

        scroll.bind(pos=update_bg, size=update_bg)

        grid = GridLayout(
            cols=2,
            spacing=UIStyle.GRID_SPACING,
            padding=[
                UIStyle.GRID_PADDING_SIDE,
                UIStyle.GRID_PADDING_TOP,
                UIStyle.GRID_PADDING_SIDE,
                UIStyle.GRID_PADDING_SIDE
            ],
            size_hint_y=None
        )
        grid.bind(minimum_height=grid.setter("height"))

        for pair in pairs:
            card = FlipCard(
                front_image=pair["data"]["image"],
                front_label=pair["data"]["krl"],
                back_image=pair["related_data"]["image"],
                back_label=pair["related_data"]["krl"],
                size_hint=(1, None),
                height=UIStyle.CARD_HEIGHT
            )
            card.meta = {
                "front_id": pair["key"],
                "back_id": pair["related_key"],
                "front_cat": front_cat,
                "back_cat": back_cat,
            }
            card.set_tap_handler(self._on_card_tap)
            grid.add_widget(card)
            self.cards.append(card)

        scroll.add_widget(grid)
        self.add_widget(scroll)

    def _audio(self):
        return getattr(App.get_running_app(), "audio", None)

    def _play(self, category, entity_id, on_complete):
        audio = self._audio()
        if audio:
            audio.play_entity(category, entity_id, on_complete=on_complete)
        else:
            Clock.schedule_once(
                lambda *_: on_complete(), UIStyle.AUDIO_PLACEHOLDER_DURATION
            )

    def _on_card_tap(self, card: FlipCard):
        if self._busy:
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
        """Tap flow: enlarge+name → pause → flip (still large) → track → shrink."""
        opening = not card.is_flipped

        def after_enlarge():
            cat = card.meta["front_cat"] if opening else card.meta["back_cat"]
            eid = card.meta["front_id"] if opening else card.meta["back_id"]
            self._play(cat, eid, on_complete=after_name)

        def after_name():
            self._pause_ev = Clock.schedule_once(
                lambda *_: do_flip(), UIStyle.EXPLORE_FLIP_PAUSE
            )

        def do_flip():
            self._pause_ev = None
            if opening:
                card.flip_to_back(on_complete=after_flip)
            else:
                card.flip_to_front(on_complete=after_flip)

        def after_flip():
            cat = card.meta["back_cat"] if opening else card.meta["front_cat"]
            eid = card.meta["back_id"] if opening else card.meta["front_id"]
            self._play(cat, eid, on_complete=after_track)

        def after_track():
            card.shrink_image(on_complete=finish)

        def finish():
            if opening:
                self.current_open = card
                self.flipped_cards.add(id(card))
            else:
                if self.current_open is card:
                    self.current_open = None
            self._busy = False
            self._maybe_show_next()

        card.enlarge_image(on_complete=after_enlarge)

    def _maybe_show_next(self):
        if len(self.flipped_cards) >= self.total_count:
            self.show_next(callback=App.get_running_app().go_back)
