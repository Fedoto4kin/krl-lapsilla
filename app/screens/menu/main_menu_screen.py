from kivy.uix.boxlayout import BoxLayout
from kivy.app import App

from paths import load_config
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

        palette = UIStyle.MENU_INK_COLORS
        for i, item in enumerate(cfg.get("items", [])):
            ink = item.get("ink", palette[i % len(palette)])
            btn = MenuButton(
                title=item.get("title") or item.get("text", ""),
                subtitle=item.get("subtitle", ""),
                ink=ink,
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
