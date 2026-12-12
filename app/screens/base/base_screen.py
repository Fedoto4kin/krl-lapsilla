from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from widgets.back_button import BackButton
from widgets.next_button import NextButton


class BaseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._root_layout = FloatLayout(size_hint=(1, 1))
        super().add_widget(self._root_layout)
        self.bind(size=self._fit_root, pos=self._fit_root)

        # Mid-side gutters (UIStyle.NAV_CENTER_Y); left clears kiosk EdgeTab.
        self._back_btn = BackButton(edge="left")
        self._root_layout.add_widget(self._back_btn)
        Clock.schedule_once(lambda *_: self._back_btn._update(), 0)

        self._next_btn = NextButton(
            edge="right",
            opacity=0,
            disabled=True,
        )
        self._root_layout.add_widget(self._next_btn)
        Clock.schedule_once(lambda *_: self._next_btn._update(), 0)

    def _fit_root(self, *_):
        if hasattr(self, "_root_layout"):
            # Screen is a RelativeLayout: children use local (0,0), not Screen.pos
            # in the ScreenManager (that offset breaks hit-tests when windowed).
            self._root_layout.size = self.size
            self._root_layout.pos = (0, 0)

    def on_parent(self, instance, parent):
        # Keep screen sized with ScreenManager (avoids stuck 100×100 default).
        if parent is None:
            return
        self.size = parent.size
        parent.bind(size=self._sync_size_from_parent)

    def _sync_size_from_parent(self, parent, size):
        self.size = size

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
