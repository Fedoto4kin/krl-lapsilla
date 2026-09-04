from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle
from kivy.app import App

from screens.base.base_screen import BaseScreen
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

    def start_with_config(self, config: dict):
        self.explore_config = config

    def on_enter(self):
        if not self.explore_config:
            return
        self.clear_widgets()
        self.hide_next()
        self.flipped_cards = set()
        self.cards = []
        self.current_open = None
        self._build()

    def _build(self):
        app = App.get_running_app()
        relation_key = self.explore_config["relation_key"]
        service = app.get_service(relation_key, "explore")
        pairs = service.get_pairs()
        self.total_count = len(pairs)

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
            card.set_flip_callback(self._on_flip)
            grid.add_widget(card)
            self.cards.append(card)

        scroll.add_widget(grid)
        self.add_widget(scroll)

    def _on_flip(self, card):
        if card.is_flipped:
            if self.current_open and self.current_open is not card and self.current_open.is_flipped:
                self.current_open.on_release()

            self.current_open = card
            self.flipped_cards.add(id(card))
        else:
            if self.current_open is card:
                self.current_open = None

        if len(self.flipped_cards) >= self.total_count:
            self.show_next(callback=App.get_running_app().go_back)
