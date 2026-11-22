import os

# Input config before Window/App — see bootstrap_input.py.
from bootstrap_input import apply_input_config

apply_input_config()

from kivy.app import App
from kivy.base import EventLoop
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.screenmanager import ScreenManager

from navigation.stack import NavigationStack
from paths import ASSETS_DIR, load_data
from registry import ENTITY_FILES, RELATION_MAP
from screens.menu.main_menu_screen import MainMenuScreen
from screens.menu.game_select_screen import GameSelectScreen
from screens.menu.stub_screen import StubScreen
from screens.game.match_game_screen import MatchGameScreen
from screens.game.explore_screen import ExploreScreen
from screens.game.drag_feed_screen import DragFeedScreen
from screens.game.pair_review_screen import PairReviewScreen

from services import (
    MatchService,
    ExploreService,
    DragFeedService,
    PairReviewService,
    AudioService,
    ProgressService,
)
from services.demo_controller import DemoController
from widgets.demo_badge import DemoBadge


def release_stuck_touches():
    """End any active grab/touch so a mid-drag leave cannot freeze input."""
    touches = getattr(EventLoop, "touches", None)
    if not touches:
        return
    for touch in list(touches):
        for wref in list(getattr(touch, "grab_list", []) or []):
            widget = wref() if wref is not None else None
            if widget is not None:
                try:
                    touch.ungrab(widget)
                except Exception:
                    pass
        try:
            EventLoop.post_dispatch_input("end", touch)
        except Exception:
            pass


class GameApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sm = None
        self.nav = None
        self.relations = None
        self.match_hides = {}
        self.entities = {}
        self.audio = None
        self.progress = None
        self.demo = None
        self.demo_badge = None
        self._root_layout = None
        self._demo_exit_bound = False
        # Current map node while a game runs: {"map_id", "node_id"}.
        self.progress_ctx = None
        # Turntable focus on main menu (radians); survives leave/re-enter.
        self.main_menu_angle = 0.0

    def build(self):
        self.title = "Karielan keildä lapšilla"

        self.entities = {}
        for entity_type, filename in ENTITY_FILES.items():
            path = os.path.join(ASSETS_DIR, "data", filename)
            if os.path.isfile(path):
                self.entities[entity_type] = load_data(filename)

        self.relations = load_data("relation.json")
        self.match_hides = load_data("match_hide.json")
        unknown = set(self.match_hides) - set(RELATION_MAP)
        if unknown:
            raise ValueError(
                f"match_hide.json has unknown relations: {sorted(unknown)}"
            )
        self.audio = AudioService(ASSETS_DIR)
        progress_path = os.path.join(self.user_data_dir, "map_progress.json")
        self.progress = ProgressService(progress_path)
        self.demo = DemoController(self)

        self.nav = NavigationStack()
        self.sm = ScreenManager(size_hint=(1, 1))
        self.nav.reset("main_menu")

        Window.clearcolor = (1, 1, 1, 1)

        self.sm.add_widget(MainMenuScreen(name="main_menu"))
        self.sm.add_widget(GameSelectScreen(name="game_select"))
        self.sm.add_widget(StubScreen(name="stub_home"))
        self.sm.add_widget(StubScreen(name="stub_baby"))
        self.sm.add_widget(MatchGameScreen(name="match_game"))
        self.sm.add_widget(ExploreScreen(name="explore"))
        self.sm.add_widget(DragFeedScreen(name="drag_feed"))
        self.sm.add_widget(PairReviewScreen(name="pair_review"))

        root = FloatLayout(size_hint=(1, 1))
        root.add_widget(self.sm)
        self.demo_badge = DemoBadge()
        root.add_widget(self.demo_badge)
        self._root_layout = root

        def _fit(*_):
            if Window.width > 0 and Window.height > 0:
                root.size = Window.size
                self.sm.size = Window.size

        Window.bind(on_resize=_fit)
        Clock.schedule_once(_fit, 0)
        Clock.schedule_once(_fit, 0.05)

        return root

    def get_entities(self, entity_type: str) -> dict:
        if entity_type not in self.entities:
            raise ValueError(
                f"Unknown or unloaded entity type: {entity_type!r}. "
                f"Loaded: {sorted(self.entities)}"
            )
        return self.entities[entity_type]

    def get_service(
        self,
        relation_key: str,
        service_type: str,
        entity_type: str = None,
        option_type: str = None,
    ):
        if relation_key not in RELATION_MAP:
            raise ValueError(f"Unknown relation_key: {relation_key}")

        subject_type, related_type = RELATION_MAP[relation_key]

        if subject_type not in self.entities:
            raise ValueError(
                f"Subject entities for {relation_key!r} not loaded "
                f"(type {subject_type!r})"
            )
        if related_type not in self.entities:
            raise ValueError(
                f"Related entities for {relation_key!r} not loaded "
                f"(type {related_type!r})"
            )

        subject = self.entities[subject_type]
        related = self.entities[related_type]

        if service_type == "match":
            direction = self._match_direction(
                relation_key, entity_type, option_type
            )
            return MatchService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
                direction=direction,
                hides=self.match_hides.get(relation_key) or [],
            )
        elif service_type == "explore":
            return ExploreService(
                entities=subject,
                relations=self.relations,
                relation_key=relation_key,
                related_entities=related,
            )
        elif service_type == "drag_feed":
            return DragFeedService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
                hides=self.match_hides.get(relation_key) or [],
            )
        elif service_type == "pair_review":
            return PairReviewService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
            )
        else:
            raise ValueError(f"Unknown service_type: {service_type}")

    def _match_direction(self, relation_key, entity_type, option_type):
        subject_type, related_type = RELATION_MAP[relation_key]
        if entity_type is None or option_type is None:
            return "forward"
        if entity_type == subject_type and option_type == related_type:
            return "forward"
        if entity_type == related_type and option_type == subject_type:
            return "reverse"
        raise ValueError(
            f"entity_type/option_type ({entity_type!r}/{option_type!r}) "
            f"do not match RELATION_MAP[{relation_key!r}]="
            f"({subject_type!r}, {related_type!r})"
        )

    def go_to(self, screen_name):
        release_stuck_touches()
        self.nav.push(screen_name)
        self.sm.current = screen_name

    def go_back(self):
        release_stuck_touches()
        prev = self.nav.pop()
        if prev:
            self.sm.current = prev

    def go_home(self):
        """Return to main menu and reset the navigation stack."""
        release_stuck_touches()
        self.nav.reset("main_menu")
        self.sm.current = "main_menu"

    def set_progress_context(self, map_id: str | None, node_id: str | None):
        if map_id and node_id:
            self.progress_ctx = {"map_id": map_id, "node_id": node_id}
        else:
            self.progress_ctx = None

    def mark_progress_started(self):
        ctx = self.progress_ctx
        if not ctx or not self.progress:
            return
        self.progress.mark_started(ctx["map_id"], ctx["node_id"])

    def mark_progress_done(self):
        ctx = self.progress_ctx
        if not ctx or not self.progress:
            return
        self.progress.mark_done(ctx["map_id"], ctx["node_id"])

    def reset_progress(self):
        if self.progress:
            self.progress.reset_all()
        self.progress_ctx = None

    def reset_map_progress(self, map_id: str):
        if self.progress:
            self.progress.reset_map(map_id)

    def bind_demo_exit(self):
        if self._demo_exit_bound:
            return
        Window.bind(
            on_touch_down=self._on_demo_user_touch,
            on_key_down=self._on_demo_user_key,
        )
        self._demo_exit_bound = True

    def unbind_demo_exit(self):
        if not self._demo_exit_bound:
            return
        Window.unbind(
            on_touch_down=self._on_demo_user_touch,
            on_key_down=self._on_demo_user_key,
        )
        self._demo_exit_bound = False

    def _on_demo_user_touch(self, _window, _touch):
        demo = self.demo
        if demo and demo.active and not demo.injecting:
            demo.stop()
        return False

    def _on_demo_user_key(self, _window, _key, *_args):
        demo = self.demo
        if demo and demo.active and not demo.injecting:
            demo.stop()
        return False


if __name__ == "__main__":
    GameApp().run()
