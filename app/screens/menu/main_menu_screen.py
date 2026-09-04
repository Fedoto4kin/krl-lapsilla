from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Rectangle, Color
from kivy.app import App

from screens.base.base_screen import BaseScreen
from widgets.menu_button import MenuButton
from widgets.ui_style import UIStyle


class MainMenuScreen(BaseScreen):
    def on_enter(self):
        self.clear_widgets()
        self._back_btn.opacity = 0
        self._back_btn.disabled = True

        root = BoxLayout(
            orientation="vertical",
            padding=UIStyle.PADDING_LG,
            spacing=UIStyle.SPACING_LG
        )

        with root.canvas.before:
            Color(1, 1, 1, 1)
            self.bg_rect = Rectangle(
                source="assets/images/background.png",
                pos=root.pos,
                size=root.size
            )

        def update_bg(*_):
            self.bg_rect.pos = root.pos
            self.bg_rect.size = root.size

        root.bind(pos=update_bg, size=update_bg)

        btn_food = MenuButton(
            text="[b]Ken midä šyöy?[/b]\n[i][color=777777]Кто что ест?[/color][/i]",
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.25),
        )
        btn_food.bind(on_release=lambda *_: self._open_menu("menus/food_games_map.json"))
        root.add_widget(btn_food)

        btn_home = MenuButton(
            text="[b]Ken missä eläy?[/b]\n[i][color=777777]Кто где живёт?[/color][/i]",
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.25),
        )
        btn_home.bind(on_release=lambda *_: App.get_running_app().go_to("stub_home"))
        root.add_widget(btn_home)

        btn_baby = MenuButton(
            text="[b]Zvierit da poigazet[/b]\n[i][color=777777]Животные и детёныши[/color][/i]",
            font_size=UIStyle.FONT_XL,
            size_hint=(1, 0.25),
        )
        btn_baby.bind(on_release=lambda *_: App.get_running_app().go_to("stub_baby"))
        root.add_widget(btn_baby)

        self.add_widget(root)

    def _open_menu(self, config_path: str):
        app = App.get_running_app()
        app.root.get_screen("game_select").start_with_config(config_path)
        app.go_to("game_select")
