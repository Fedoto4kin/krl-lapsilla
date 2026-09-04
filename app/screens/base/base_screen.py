from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from widgets.back_button import BackButton
from widgets.next_button import NextButton


class BaseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._root_layout = FloatLayout()
        super().add_widget(self._root_layout)

        self._back_btn = BackButton(
            pos_hint={"x": 0.02, "top": 0.98}
        )
        self._root_layout.add_widget(self._back_btn)
        Clock.schedule_once(lambda *_: self._back_btn._update(), 0)

        self._next_btn = NextButton(
            pos_hint={"right": 0.98, "top": 0.98},
            opacity=0,
            disabled=True
        )
        self._root_layout.add_widget(self._next_btn)
        Clock.schedule_once(lambda *_: self._next_btn._update(), 0)

    def show_next(self, callback):
        self._next_btn.set_callback(callback)
        self._next_btn.opacity = 1
        self._next_btn.disabled = False

    def hide_next(self):
        self._next_btn.set_callback(None)
        self._next_btn.opacity = 0
        self._next_btn.disabled = True

    def add_widget(self, widget, **kwargs):
        if hasattr(self, '_root_layout'):
            self._root_layout.remove_widget(self._back_btn)
            self._root_layout.remove_widget(self._next_btn)
            self._root_layout.add_widget(widget, **kwargs)
            self._root_layout.add_widget(self._back_btn)
            self._root_layout.add_widget(self._next_btn)
            Clock.schedule_once(lambda *_: self._back_btn._update(), 0)
            Clock.schedule_once(lambda *_: self._next_btn._update(), 0)
        else:
            super().add_widget(widget, **kwargs)

    def clear_widgets(self, children=None):
        if hasattr(self, '_root_layout'):
            to_remove = [
                w for w in self._root_layout.children[:]
                if w is not self._back_btn and w is not self._next_btn
            ]
            for w in to_remove:
                self._root_layout.remove_widget(w)
        else:
            super().clear_widgets(children)

    def set_previous(self, name):
        self.previous_screen = name