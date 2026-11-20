from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Line, Ellipse, Rectangle
from kivy.app import App
from kivy.core.window import Window

from paths import asset_path, load_config
from screens.base.base_screen import BaseScreen
from widgets.map_node import MapNode
from widgets.ui_style import UIStyle


DEFAULT_ZIGZAG = [
    (0.47, 0.10),
    (0.63, 0.35),
    (0.28, 0.48),
    (0.6, 0.66),
    (0.31, 0.91),
]

DEFAULT_MAP_HEIGHT_FACTOR = 1.9
DEFAULT_TRAIL_COLOR = (0.6, 0.85, 0.7, 1)


def bezier_points(p0, p1, steps=30, direction=1):
    cx = (p0[0] + p1[0]) / 2
    cy = (p0[1] + p1[1]) / 2
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    ctrl = (cx - dy * 0.3 * direction, cy + dx * 0.3 * direction)

    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t ** 2 * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t ** 2 * p1[1]
        pts += [x, y]
    return pts


def extend_zigzag(base_positions, count):
    """Extend zigzag pattern so there are at least `count` relative positions."""
    positions = [tuple(p) for p in base_positions]
    if not positions:
        positions = list(DEFAULT_ZIGZAG)

    while len(positions) < count:
        prev = positions[-1]
        prev2 = positions[-2] if len(positions) >= 2 else (1.0 - prev[0], prev[1])
        step_y = abs(prev[1] - prev2[1]) if len(positions) >= 2 else 0.2
        if step_y < 0.05:
            step_y = 0.2
        # Alternate left/right relative to previous node
        new_x = 0.63 if prev[0] < 0.5 else 0.28
        new_y = prev[1] + step_y
        positions.append((new_x, new_y))

    return positions[:count]


class GameSelectScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.menu_config = None

    def start_with_config(self, config_path: str):
        self.menu_config = load_config(config_path)
        # Rebuild before navigation so the transition shows the new trail colour.
        self._build_map()

    def _layout_settings(self):
        layout_cfg = self.menu_config.get("layout") or {}
        positions = layout_cfg.get("positions") or DEFAULT_ZIGZAG
        height_factor = layout_cfg.get(
            "map_height_factor", DEFAULT_MAP_HEIGHT_FACTOR
        )
        trail_color = layout_cfg.get("trail_color", DEFAULT_TRAIL_COLOR)
        return positions, height_factor, trail_color

    def _build_map(self, *_):
        self.clear_widgets()

        buttons = self.menu_config["buttons"]
        base_positions, height_factor, trail_color = self._layout_settings()

        # Normalize ry into 0..1 span; if generated beyond 1, stretch map height
        rel_positions = extend_zigzag(base_positions, len(buttons))
        max_ry = max(p[1] for p in rel_positions) if rel_positions else 1.0
        ry_span = max(max_ry, 1.0)
        map_height = Window.height * height_factor * ry_span
        # Window.width: self.width can still be the default 100 on first open
        # before ScreenManager has laid the screen out.
        screen_width = Window.width

        scroll = ScrollView(do_scroll_x=False, size_hint=(1, 1))
        layout = FloatLayout(
            size=(screen_width, map_height),
            size_hint=(1, None),
            height=map_height,
        )

        bg_src = self.menu_config.get(
            "background", "assets/images/common/select_game_background.png"
        )
        with layout.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(
                source=asset_path(bg_src),
                pos=layout.pos,
                size=layout.size,
            )

        def update_bg(*_):
            self._bg.pos = layout.pos
            self._bg.size = layout.size

        layout.bind(pos=update_bg, size=update_bg)

        positions = []
        for rx, ry in rel_positions:
            px = screen_width * rx
            py = map_height * (1 - ry / ry_span)
            positions.append((px, py))

        with layout.canvas.before:
            for i in range(len(positions) - 1):
                direction = 1 if i % 2 == 0 else -1
                pts = bezier_points(
                    positions[i], positions[i + 1], direction=direction
                )

                Color(*trail_color)
                Line(
                    points=pts,
                    width=UIStyle.PATH_WIDTH,
                    cap="round",
                    joint="round",
                )

                for s in range(1, 6):
                    idx = int(s / 6 * (len(pts) // 2)) * 2
                    Color(1, 1, 1, 0.6)
                    Ellipse(
                        pos=(
                            pts[idx] - UIStyle.PATH_DOT_OFFSET,
                            pts[idx + 1] - UIStyle.PATH_DOT_OFFSET,
                        ),
                        size=(UIStyle.PATH_DOT_SIZE, UIStyle.PATH_DOT_SIZE),
                    )

        node_radius = UIStyle.NODE_RADIUS

        for i, btn_cfg in enumerate(buttons):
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
                pos=(cx - node_radius, cy - node_radius),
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

        elif action in ("match", "game"):
            cfg = load_config(btn_cfg["config"])
            screen = app.root.get_screen("match_game")
            screen.start_with_config(cfg)
            app.go_to("match_game")

        elif action == "explore":
            screen = app.root.get_screen("explore")
            screen.start_with_config(btn_cfg)
            app.go_to("explore")

        elif "screen" in btn_cfg:
            screen_name = btn_cfg["screen"]
            screen = app.root.get_screen(screen_name)
            if "config" in btn_cfg and hasattr(screen, "start_with_config"):
                cfg = load_config(btn_cfg["config"])
                screen.start_with_config(cfg)
            elif hasattr(screen, "start_with_config"):
                screen.start_with_config(btn_cfg)
            app.go_to(screen_name)

        else:
            raise ValueError(f"Unknown menu action: {action!r}")
