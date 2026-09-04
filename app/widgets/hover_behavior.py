from kivy.core.window import Window
from kivy.properties import BooleanProperty


class HoverBehavior:
    hovered = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.bind(mouse_pos=self.on_mouse_pos)

    def on_mouse_pos(self, _, pos):
        if not self.get_root_window():
            return

        inside = self.collide_point(*self.to_widget(*pos))
        if inside and not self.hovered:
            self.hovered = True
            if hasattr(self, "on_enter"):
                self.on_enter()
        elif not inside and self.hovered:
            self.hovered = False
            if hasattr(self, "on_leave"):
                self.on_leave()
