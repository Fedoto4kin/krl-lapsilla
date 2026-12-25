from kivy.app import App

from builds.profile import app_profile
from core.play_mode import theme_open, uses_play_modes
from paths import load_config
from screens.base.base_screen import BaseScreen
from services.theme_trail import theme_done, theme_rows
from widgets.pilot_tool_button import PilotToolButton
from widgets.theme_carousel import ThemeCarousel


class MainMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._carousel = None
        self._pilot_tools = None

    def on_enter(self):
        self._back_btn.opacity = 0
        self._back_btn.disabled = True

        app = App.get_running_app()
        saved = float(getattr(app, "main_menu_angle", 0.0))

        if self._carousel is None:
            cfg = load_config("menus/main_menu.json")
            self._carousel = ThemeCarousel(
                items=cfg.get("items", []),
                on_select=self._handle_item,
                size_hint=(1, 1),
                angle=saved,
            )
            self._carousel.bind(angle=self._persist_angle)
            self.add_widget(self._carousel)
            self._add_pilot_tools()
        elif abs(self._carousel.angle - saved) > 1e-6:
            self._carousel.angle = saved
        self._refresh_theme_marks()

    def _refresh_theme_marks(self):
        """Game builds: a check on each theme whose trail is fully done."""
        if self._carousel is None:
            return
        if not app_profile().theme_gates():
            self._carousel.set_done_flags([])
            self._carousel.set_locked_flags([])
            return
        app = App.get_running_app()
        progress = getattr(app, "progress", None) if app is not None else None
        mode = getattr(app, "play_mode", None) if app is not None else None
        menu = load_config("menus/main_menu.json")
        rows = theme_rows(menu.get("items") or [], load_config)
        flags = []
        locked = []
        for item in menu.get("items") or []:
            if item.get("action") != "menu":
                flags.append(False)
                locked.append(False)
                continue
            row = theme_rows([item], load_config)
            if not row:
                flags.append(False)
                locked.append(False)
                continue
            map_id = row[0]["map_id"]
            flags.append(theme_done(progress, map_id, row[0]["node_ids"]))
            opened = theme_open(progress, mode, map_id, rows, app_profile())
            locked.append(not opened)
        self._carousel.set_done_flags(flags)
        self._carousel.set_locked_flags(locked)

    def _add_pilot_tools(self):
        """Temporary pilot controls; later → hidden gesture / admin panel.

        Demo/robot button only on kiosk (M1). Reset stays for all builds for now.
        Mode switch on web/android is temporary until the parental section (2.7).
        """
        if self._pilot_tools is not None:
            return
        reset_btn = PilotToolButton(
            image="assets/images/ui/reset_progress.png",
            on_press_cb=self._on_reset_progress,
            border=False,
            spin_on_press=True,
            pos_hint={"x": 0.02, "top": 0.98},
        )
        self.add_widget(reset_btn)
        tools = [reset_btn]
        if uses_play_modes(app_profile()):
            mode_btn = PilotToolButton(
                text="режим",
                on_press_cb=self._on_switch_mode,
                pos_hint={"right": 0.98, "top": 0.98},
            )
            self.add_widget(mode_btn)
            tools.append(mode_btn)
        if app_profile().demo_enabled():
            demo_btn = PilotToolButton(
                image="assets/images/ui/demo_robot.png",
                on_press_cb=self._on_start_demo,
                pos_hint={"right": 0.98, "top": 0.98},
            )
            self.add_widget(demo_btn)
            tools.append(demo_btn)
        self._pilot_tools = tuple(tools)

    def _on_reset_progress(self):
        app = App.get_running_app()
        if app is not None:
            app.reset_progress()
        self._refresh_theme_marks()

    def _on_switch_mode(self):
        app = App.get_running_app()
        if app is None:
            return
        self._persist_angle()
        app.go_to("mode_select")

    def _on_start_demo(self):
        app = App.get_running_app()
        demo = getattr(app, "demo", None) if app is not None else None
        if demo is not None:
            demo.start()

    def on_leave(self, *args):
        self._persist_angle()
        super().on_leave(*args)

    def _persist_angle(self, *_):
        if self._carousel is None:
            return
        app = App.get_running_app()
        if app is not None:
            app.main_menu_angle = float(self._carousel.angle)

    def _handle_item(self, item: dict):
        action = item["action"]
        app = App.get_running_app()
        self._persist_angle()
        if action == "menu":
            self._open_menu(item["config"])
        elif action == "stub":
            app.go_to(item["target"])
        else:
            raise ValueError(f"Unknown main menu action: {action!r}")

    def _open_menu(self, config_path: str):
        app = App.get_running_app()
        if uses_play_modes(app_profile()):
            cfg = load_config(config_path)
            menu = load_config("menus/main_menu.json")
            rows = theme_rows(menu.get("items") or [], load_config)
            opened = theme_open(
                getattr(app, "progress", None),
                getattr(app, "play_mode", None),
                cfg.get("id"),
                rows,
                app_profile(),
            )
            if not opened:
                return
        app.sm.get_screen("game_select").start_with_config(config_path)
        app.go_to("game_select")
