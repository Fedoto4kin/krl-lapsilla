from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Rectangle, Color
from kivy.app import App

from paths import asset_path, load_config
from screens.base.base_screen import BaseScreen
from widgets.menu_button import MenuButton
from widgets.ui_style import UIStyle


class MainMenuScreen(BaseScreen):
    def on_enter(self):
        self.clear_widgets()
        self._back_btn.opacity = 0
        self._back_btn.disabled = True

        cfg = load_config("menus/main_menu.json")

        root = BoxLayout(
            orientation="vertical",
            padding=UIStyle.PADDING_LG,
            spacing=UIStyle.SPACING_LG
        )

        bg_src = cfg.get("background", "assets/images/background.png")
        with root.canvas.before:
            Color(1, 1, 1, 1)
            self.bg_rect = Rectangle(
                source=asset_path(bg_src),
                pos=root.pos,
                size=root.size
            )

        def update_bg(*_):
            self.bg_rect.pos = root.pos
            self.bg_rect.size = root.size

        root.bind(pos=update_bg, size=update_bg)

        for item in cfg.get("items", []):
            btn = MenuButton(
                text=item["text"],
                font_size=UIStyle.FONT_XL,
                size_hint=(1, 0.25),
            )
            btn.bind(on_release=lambda _, it=item: self._handle_item(it))
            root.add_widget(btn)

        self.add_widget(root)

    def _handle_item(self, item: dict):
        action = item["action"]
        app = App.get_running_app()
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
