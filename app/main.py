import os
import json

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager

from navigation.stack import NavigationStack
from screens.menu.main_menu_screen import MainMenuScreen
from screens.menu.game_select_screen import GameSelectScreen
from screens.menu.stub_screen import StubScreen
from screens.game.match_game_screen import MatchGameScreen
from screens.game.explore_screen import ExploreScreen

from services import MatchService, ExploreService, AudioService


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "assets", "data")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def load_json(filename):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# маппинг relation_key → (entities, related_entities)
RELATION_MAP = {
    "eats": ("entities_animals", "entities_food"),
    "home": ("entities_animals", "entities_home"),
    "baby": ("entities_animals", "entities_baby"),
}


class GameApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sm = None
        self.nav = None
        self.relations = None
        self.entities_food = None
        self.entities_animals = None
        self.audio = None

    def build(self):
        self.title = "Karielan keildä lapšilla"

        self.entities_animals = load_json("entities_animals.json")
        self.entities_food = load_json("entities_food.json")
        self.relations = load_json("relation.json")
        self.audio = AudioService(ASSETS_DIR)

        self.nav = NavigationStack()
        self.sm = ScreenManager()
        self.nav.reset("main_menu")

        Window.clearcolor = (1, 1, 1, 1)

        self.sm.add_widget(MainMenuScreen(name="main_menu"))
        self.sm.add_widget(GameSelectScreen(name="game_select"))
        self.sm.add_widget(StubScreen(name="stub_home"))
        self.sm.add_widget(StubScreen(name="stub_baby"))
        self.sm.add_widget(MatchGameScreen(name="match_game"))
        self.sm.add_widget(ExploreScreen(name="explore"))

        return self.sm

    def _get_entities(self, name):
        return getattr(self, name, None)

    def get_entities(self, entity_type: str) -> dict:
        mapping = {
            "animal": self.entities_animals,
            "food": self.entities_food,
        }
        return mapping.get(entity_type)

    def get_service(self, relation_key: str, service_type: str):
        if relation_key not in RELATION_MAP:
            raise ValueError(f"Unknown relation_key: {relation_key}")

        entities_name, related_name = RELATION_MAP[relation_key]
        entities = self._get_entities(entities_name)
        related = self._get_entities(related_name)

        if service_type == "match":
            return MatchService(
                entities=related,
                relations=self.relations,
                relation_key=relation_key
            )
        elif service_type == "explore":
            return ExploreService(
                entities=entities,
                relations=self.relations,
                relation_key=relation_key,
                related_entities=related
            )
        else:
            raise ValueError(f"Unknown service_type: {service_type}")

    def go_to(self, screen_name):
        self.nav.push(screen_name)
        self.sm.current = screen_name

    def go_back(self):
        prev = self.nav.pop()
        if prev:
            self.sm.current = prev


if __name__ == "__main__":
    GameApp().run()
