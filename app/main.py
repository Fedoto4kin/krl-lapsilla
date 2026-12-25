import os

# Distinct X11 WM_CLASS before SDL creates the window so Cinnamon/DE taskbars
# don't match python3.desktop and override the app icon with the Python logo.
os.environ.setdefault("SDL_VIDEO_X11_WMCLASS", "karielan-lapsilla")
os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")

# Input config before Window/App — see bootstrap_input.py.
from bootstrap_input import apply_input_config

apply_input_config()

from kivy.config import Config
from paths import ASSETS_DIR, asset_path, load_data
from runtime_settings import (
    KRL_FULLSCREEN,
    KRL_FULLSCREEN_EXCLUSIVE,
    KRL_HIDE_CURSOR,
    KRL_IDLE_SEC,
    idle_from_profile,
)

# Fullscreen before SDL creates the window.
# Like voices-of-krl Qt showFullScreen(): SDL_WINDOW_FULLSCREEN_DESKTOP via
# Kivy fullscreen="auto" — real fullscreen, no RandR mode switch.
# Exclusive SDL_WINDOW_FULLSCREEN only if KRL_FULLSCREEN_EXCLUSIVE=1.
if KRL_FULLSCREEN:
    if KRL_FULLSCREEN_EXCLUSIVE:
        Config.set("graphics", "fullscreen", "1")
    else:
        Config.set("graphics", "fullscreen", "auto")
if KRL_HIDE_CURSOR:
    Config.set("graphics", "show_cursor", "0")

# X11 _NET_WM_ICON silently drops icons > ~256 KB (256x256 and 1024x1024 exceed
# XMaxRequestSize on Xorg/SDL2); keep 1024x1024 app_icon.png for APK/HiDPI.
_APP_ICON = asset_path("assets/images/ui/app_icon_128.png")
if not os.path.isfile(_APP_ICON):
    _APP_ICON = asset_path("assets/images/ui/app_icon.png")
if os.path.isfile(_APP_ICON):
    Config.set("kivy", "window_icon", _APP_ICON)

from kivy.animation import Animation
from kivy.app import App
from kivy.base import EventLoop
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.screenmanager import NoTransition, ScreenManager

from builds.profile import current_profile
from navigation.stack import NavigationStack
from registry import ENTITY_FILES, RELATION_MAP
from core.play_mode import (
    load_mode,
    progress_filename,
    save_mode,
    unlock_free,
    uses_play_modes,
    writes_progress,
)
from screens.menu.intro_screen import IntroScreen
from screens.menu.main_menu_screen import MainMenuScreen
from screens.menu.mode_select_screen import ModeSelectScreen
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
    IdleService,
)
from services.demo_controller import DemoController
from widgets.demo_badge import DemoBadge

_SCREENS = (
    (IntroScreen, "intro"),
    (ModeSelectScreen, "mode_select"),
    (MainMenuScreen, "main_menu"),
    (GameSelectScreen, "game_select"),
    (StubScreen, "stub_home"),
    (StubScreen, "stub_baby"),
    (MatchGameScreen, "match_game"),
    (ExploreScreen, "explore"),
    (DragFeedScreen, "drag_feed"),
    (PairReviewScreen, "pair_review"),
)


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
        self.play_mode = None
        self.play_mode_path = None
        self.profile = None
        self.demo = None
        self.demo_badge = None
        self.idle = None
        self._root_layout = None
        self._intro_fade = None
        # Current map node while a game runs: {"map_id", "node_id"}.
        self.progress_ctx = None
        # Non-kiosk: after Next from a finished game, map centers on the invite.
        self.map_return_focus_invite = False
        # Turntable focus on main menu (radians); survives leave/re-enter.
        self.main_menu_angle = 0.0

    def build(self):
        self.title = "Karielan keildä lapšilla"
        if os.path.isfile(_APP_ICON):
            self.icon = _APP_ICON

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
        self.profile = current_profile()
        self.play_mode_path = os.path.join(self.user_data_dir, "play_mode.json")
        self.play_mode = load_mode(self.play_mode_path)
        self.progress = self._open_progress()
        self.demo = (
            DemoController(self) if self.profile.demo_enabled() else None
        )
        self.idle = IdleService(
            self,
            enabled=idle_from_profile(self.profile.idle_default()),
            kiosk=self.profile.idle_default(),
            timeout_sec=KRL_IDLE_SEC,
        )

        self.nav = NavigationStack()
        self.sm = ScreenManager(size_hint=(1, 1))
        # Cold start: intro on every build (empty nav). go_home/idle use
        # attract_home_screen() — intro only on kiosk, else main_menu.
        start = "intro"
        self.nav.reset(start)

        Window.clearcolor = (1, 1, 1, 1)

        # First added screen becomes current immediately; put intro first.
        ordered = sorted(
            _SCREENS, key=lambda pair: 0 if pair[1] == start else 1
        )
        for screen_cls, screen_name in ordered:
            self.sm.add_widget(screen_cls(name=screen_name))
        self.sm.current = start

        root = FloatLayout(size_hint=(1, 1))
        root.add_widget(self.sm)
        if self.profile.demo_enabled():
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

    def on_start(self):
        # Same moment as voices showFullScreen(): apply after the window exists.
        if KRL_FULLSCREEN:
            if KRL_FULLSCREEN_EXCLUSIVE:
                Window.fullscreen = True
            else:
                Window.fullscreen = "auto"
        if KRL_HIDE_CURSOR:
            Window.show_cursor = False
            Clock.schedule_once(lambda _dt: setattr(Window, "show_cursor", False), 0.3)
        if self.idle is not None:
            self.idle.start()

    def on_stop(self):
        if self.idle is not None:
            self.idle.stop()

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
        hides = self.match_hides.get(relation_key) or []
        builders = {
            "match": lambda: MatchService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
                direction=self._match_direction(
                    relation_key, entity_type, option_type
                ),
                hides=hides,
            ),
            "explore": lambda: ExploreService(
                entities=subject,
                relations=self.relations,
                relation_key=relation_key,
                related_entities=related,
            ),
            "drag_feed": lambda: DragFeedService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
                hides=hides,
            ),
            "pair_review": lambda: PairReviewService(
                subject_entities=subject,
                related_entities=related,
                relations=self.relations,
                relation_key=relation_key,
                hides=hides,
            ),
        }
        try:
            build = builders[service_type]
        except KeyError:
            raise ValueError(f"Unknown service_type: {service_type}") from None
        return build()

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
        if self.idle is not None:
            self.idle.bump()

    def go_back(self):
        release_stuck_touches()
        prev = self.nav.pop()
        if prev:
            self.sm.current = prev
        if self.idle is not None:
            self.idle.bump()

    def attract_home_screen(self) -> str:
        """Idle / go_home root from the build profile.

        Cold start always opens intro (see build); this is only for return home.
        """
        return self.profile.home_screen()

    def go_home(self):
        """Return to attract home and reset the navigation stack."""
        release_stuck_touches()
        root = self.attract_home_screen()
        self.nav.reset(root)
        self.sm.current = root
        if self.idle is not None:
            self.idle.bump()

    def enter_main_menu(self):
        """Leave intro. A tap dissolves into the white window; demo cuts."""
        release_stuck_touches()
        demo = getattr(self, "demo", None)
        intro = self.sm.get_screen("intro") if self.sm.has_screen("intro") else None
        scripted = demo is not None and getattr(demo, "active", False)
        if scripted or intro is None or self.sm.current != "intro":
            self._cut_to_main_menu()
            return
        if self._intro_fade is not None:
            return
        anim = Animation(opacity=0, duration=0.45)
        self._intro_fade = anim

        def _done(*_args):
            self._intro_fade = None
            intro.opacity = 0
            self._cut_to_main_menu()

        anim.bind(on_complete=_done)
        anim.start(intro)

    def _cut_to_main_menu(self):
        """Show the carousel with no slide and no shader fade."""
        sm = self.sm
        previous = sm.transition
        sm.transition = NoTransition()
        target = self._after_intro_screen()
        self.nav.reset(target)
        sm.current = target
        sm.transition = previous
        if self.idle is not None:
            self.idle.bump()

    def set_progress_context(self, map_id: str | None, node_id: str | None):
        if map_id and node_id:
            self.progress_ctx = {"map_id": map_id, "node_id": node_id}
        else:
            self.progress_ctx = None

    def _after_intro_screen(self) -> str:
        if uses_play_modes(self.profile) and not self.play_mode:
            return "mode_select"
        return "main_menu"

    def map_unlock_free(self) -> bool:
        return unlock_free(self.profile, self.play_mode)

    def records_progress(self) -> bool:
        return writes_progress(self.profile, self.play_mode)

    def _open_progress(self) -> ProgressService:
        filename = progress_filename(self.profile, self.play_mode)
        return ProgressService(os.path.join(self.user_data_dir, filename))

    def set_play_mode(self, mode: str) -> None:
        self.play_mode = save_mode(self.play_mode_path, mode)
        self.progress = self._open_progress()
        self.progress_ctx = None

    def mark_progress_started(self):
        ctx = self.progress_ctx
        if not ctx or not self.progress or not self.records_progress():
            return
        self.progress.mark_started(ctx["map_id"], ctx["node_id"])

    def mark_progress_done(self):
        ctx = self.progress_ctx
        if not ctx or not self.progress or not self.records_progress():
            self.map_return_focus_invite = bool(
                ctx and self.profile.focus_invite_after_complete()
            )
            return
        self.progress.mark_done(ctx["map_id"], ctx["node_id"])
        # One-shot: this return follows a finished node. The profile decides
        # whether the map recenters on the next invite.
        self.map_return_focus_invite = True

    def reset_progress(self):
        if self.progress:
            self.progress.reset_all()
        self.progress_ctx = None

    def reset_map_progress(self, map_id: str):
        if self.progress:
            self.progress.reset_map(map_id)


if __name__ == "__main__":
    GameApp().run()
