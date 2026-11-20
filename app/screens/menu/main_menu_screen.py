from kivy.app import App

from paths import load_config
from screens.base.base_screen import BaseScreen
from widgets.theme_carousel import ThemeCarousel


class MainMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._carousel = None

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
        elif abs(self._carousel.angle - saved) > 1e-6:
            self._carousel.angle = saved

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
        app.root.get_screen("game_select").start_with_config(config_path)
        app.go_to("game_select")
