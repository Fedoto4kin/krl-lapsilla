from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from screens.base.base_screen import BaseScreen
from widgets.ui_style import UIStyle


class StubScreen(BaseScreen):
    def on_enter(self):
        self.clear_widgets()

        layout = BoxLayout(
            orientation="vertical",
            padding=UIStyle.PADDING_LG,
            spacing=UIStyle.SPACING_LG
        )

        layout.add_widget(Label(
            text="Tämä kiza ei ole vielä valmiš",
            font_size=UIStyle.FONT_XL,
            color=(0, 0, 0, 1)
        ))

        self.add_widget(layout)
