import os
import json

from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Line, Ellipse, Rectangle
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window

from screens.base.base_screen import BaseScreen
from widgets.map_node import MapNode
from widgets.ui_style import UIStyle


CONFIGS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "configs"
)

ZIGZAG = [
    (0.47, 0.10),
    (0.63, 0.35),
    (0.28, 0.48),
    (0.6, 0.66),
    (0.31, 0.91)
]

def load_config(path: str) -> dict:
    full_path = os.path.join(CONFIGS_DIR, path)
    with open(full_path, "r", encoding="utf-8") as f:
        return json.load(f)

def bezier_points(p0, p1, steps=30, direction=1):
    cx = (p0[0] + p1[0]) / 2
    cy = (p0[1] + p1[1]) / 2
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    ctrl = (cx - dy * 0.3 * direction, cy + dx * 0.3 * direction)

    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1-t)**2 * p0[0] + 2*(1-t)*t * ctrl[0] + t**2 * p1[0]
        y = (1-t)**2 * p0[1] + 2*(1-t)*t * ctrl[1] + t**2 * p1[1]
        pts += [x, y]
    return pts


class GameSelectScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.menu_config = None

    def start_with_config(self, config_path: str):
        self.menu_config = load_config(config_path)

    def on_enter(self):
        if not self.menu_config:
            return
        self.clear_widgets()
        Clock.schedule_once(self._build_map, 0)

    def _build_map(self, *_):
        self.clear_widgets()

        map_height = Window.height * 1.9
        screen_width = self.width

        scroll = ScrollView(do_scroll_x=False, size_hint=(1, 1))
        layout = FloatLayout(size=(screen_width, map_height), size_hint=(1, None), height=map_height)

        with layout.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(
                source="assets/images/common/select_game_background.png",
                pos=layout.pos,
                size=layout.size
            )

        def update_bg(*_):
            self._bg.pos = layout.pos
            self._bg.size = layout.size

        layout.bind(pos=update_bg, size=update_bg)

        buttons = self.menu_config["buttons"]

        positions = []
        for i in range(len(buttons)):
            if i >= len(ZIGZAG):
                break
            rx, ry = ZIGZAG[i]
            px = screen_width * rx
            py = map_height * (1 - ry)
            positions.append((px, py))

        with layout.canvas.before:
            for i in range(len(positions) - 1):
                direction = 1 if i % 2 == 0 else -1
                pts = bezier_points(positions[i], positions[i + 1], direction=direction)

                Color(0.6, 0.85, 0.7, 1)
                Line(points=pts, width=UIStyle.PATH_WIDTH, cap="round", joint="round")

                for s in range(1, 6):
                    idx = int(s / 6 * (len(pts) // 2)) * 2
                    Color(1, 1, 1, 0.6)
                    Ellipse(
                        pos=(pts[idx] - UIStyle.PATH_DOT_OFFSET, pts[idx + 1] - UIStyle.PATH_DOT_OFFSET),
                        size=(UIStyle.PATH_DOT_SIZE, UIStyle.PATH_DOT_SIZE)
                    )

        node_radius = UIStyle.NODE_RADIUS

        for i, btn_cfg in enumerate(buttons):
            if i >= len(positions):
                break

            cx, cy = positions[i]
            enabled = btn_cfg.get("enabled", True)
            color = btn_cfg.get("color", [0.7, 0.7, 0.7, 1])

            node = MapNode(
                label=btn_cfg["text"],
                color=color,
                enabled=enabled,
                radius=node_radius,
                size=(node_radius * 2, node_radius * 2),
                size_hint=(None, None),
                pos=(cx - node_radius, cy - node_radius)
            )

            if enabled:
                node.bind(on_release=lambda _, c=btn_cfg: self._handle_action(c))

            layout.add_widget(node)
            node._draw()

        scroll.add_widget(layout)
        self.add_widget(scroll)

    def _handle_action(self, btn_cfg: dict):
        app = App.get_running_app()
        action = btn_cfg["action"]

        if action == "stub":
            app.go_to(btn_cfg["target"])

        elif action == "game":
            cfg = load_config(btn_cfg["config"])
            screen = app.root.get_screen("match_game")
            screen.start_with_config(cfg, previous_screen="game_select")
            app.go_to("match_game")

        elif action == "explore":
            screen = app.root.get_screen("explore")
            screen.start_with_config(btn_cfg)
            app.go_to("explore")
