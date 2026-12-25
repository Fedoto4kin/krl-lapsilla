from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Line, Ellipse, Rectangle
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from builds.profile import app_profile
from paths import asset_path, load_config
from runtime_settings import map_margin_left
from screens.base.base_screen import BaseScreen
from screens.menu.game_actions import loads_game_config, screen_name_for_action
from screens.menu.map_tiles import (
    layout_nodes,
    layout_placed,
    layout_tiles,
    load_catalog,
    pin_sun_first,
    separate_node_positions,
    tiles_for_map,
    trail_between,
)
from services.progress_service import (
    STATUS_COLORS,
    STATUS_DONE,
    STATUS_NOT_STARTED,
)
from services.theme_trail import theme_done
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
# Background lags behind the trail/nodes while scrolling (depth cue).
PARALLAX_FACTOR = 0.15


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
        self._rebuilding = False
        self._scroll = None
        self._nodes_by_id: dict[str, MapNode] = {}
        self._first_node: MapNode | None = None
        # True only after start_with_config (main menu); cleared in on_enter.
        self._enter_from_menu = False
        # Exact ScrollView position when leaving a game / before resize.
        self._saved_scroll_y = None
        # Invite (or fallback) node id when entering from the main menu.
        self._focus_id = None
        Window.bind(size=self._on_window_size)

    def start_with_config(self, config_path: str):
        self.menu_config = load_config(config_path)
        self._enter_from_menu = True
        self._focus_id = None
        self._saved_scroll_y = None
        # Rebuild before navigation so the transition shows the new trail colour.
        self._build_map()

    def on_enter(self):
        if not self.menu_config:
            self._enter_from_menu = False
            return
        if self._enter_from_menu:
            # Map already built in start_with_config; only focus now that we are current.
            if self._scroll is None:
                self._build_map()
            else:
                self._apply_map_focus()
        elif self._scroll is not None and self._nodes_by_id:
            # Keep the existing map — avoid clear/rebuild flash on return from a game.
            self._refresh_progress()
            self._maybe_focus_invite_after_next()
        else:
            self._build_map()
        self._enter_from_menu = False
        self._sync_finished_theme()

    def on_leave(self, *_):
        self.stop_back_pulse()

    def _theme_is_complete(self) -> bool:
        """Game builds only: every catalog node on this map is done."""
        if not app_profile().theme_gates():
            return False
        buttons = (self.menu_config or {}).get("buttons") or []
        node_ids = [
            btn["id"]
            for btn in buttons
            if btn.get("id") and btn.get("enabled", True)
        ]
        return theme_done(self._progress(), self._map_id(), node_ids)

    def _sync_finished_theme(self):
        """Finished map pulses Back. An unfinished trail does not."""
        if self._theme_is_complete():
            self.pulse_back()
            return
        self.stop_back_pulse()

    def _on_window_size(self, *_):
        if self._rebuilding or not self.menu_config:
            return
        if self.manager is None or self.manager.current != self.name:
            return
        if self._scroll is not None:
            self._saved_scroll_y = self._scroll.scroll_y
        self._build_map()

    def _map_id(self) -> str | None:
        if not self.menu_config:
            return None
        return self.menu_config.get("id")

    def _progress(self):
        return getattr(App.get_running_app(), "progress", None)

    def _trail_order(self, buttons: list) -> list[str]:
        return [b["id"] for b in buttons if b.get("id")]

    def _catalog_enabled_ids(self, buttons: list) -> set[str]:
        return {
            b["id"]
            for b in buttons
            if b.get("id") and b.get("enabled", True)
        }

    def _theme_color(self, btn_cfg: dict) -> list:
        return btn_cfg.get(
            "color", list(STATUS_COLORS[STATUS_NOT_STARTED])
        )

    def _invite_node_id(self, buttons: list) -> str | None:
        progress = self._progress()
        map_id = self._map_id()
        if not progress or not map_id:
            return None
        return progress.next_invite(
            map_id,
            self._trail_order(buttons),
            enabled_ids=self._catalog_enabled_ids(buttons),
        )

    def _node_is_done(self, node_id: str | None) -> bool:
        progress = self._progress()
        map_id = self._map_id()
        if not progress or not map_id or not node_id:
            return False
        return progress.status(map_id, node_id) == STATUS_DONE

    def _node_playable(self, btn_cfg: dict, buttons: list) -> bool:
        """Catalog enabled + free trail or sequential (done / invite)."""
        catalog_ok = bool(btn_cfg.get("enabled", True))
        node_id = btn_cfg.get("id")
        progress = self._progress()
        map_id = self._map_id()
        app = App.get_running_app()
        unlock_free = (
            app.map_unlock_free()
            if app is not None and hasattr(app, "map_unlock_free")
            else app_profile().map_unlock_free()
        )
        if not progress or not map_id or not node_id:
            return catalog_ok and unlock_free
        return progress.is_node_playable(
            map_id,
            node_id,
            self._trail_order(buttons),
            catalog_enabled=catalog_ok,
            unlock_free=unlock_free,
            enabled_ids=self._catalog_enabled_ids(buttons),
        )

    def _resolve_focus_id(self, invite_id: str | None) -> str | None:
        """Node to scroll_to when no saved scroll_y (mainly entry from main menu)."""
        if self._enter_from_menu:
            self._focus_id = invite_id
            return self._focus_id
        if self._focus_id is not None:
            return self._focus_id
        app = App.get_running_app()
        ctx = getattr(app, "progress_ctx", None) or {}
        if ctx.get("map_id") == self._map_id() and ctx.get("node_id"):
            self._focus_id = ctx["node_id"]
            return self._focus_id
        self._focus_id = invite_id
        return self._focus_id

    def _refresh_progress(self):
        """Update done / invite / lock on existing nodes without rebuilding."""
        buttons = self.menu_config["buttons"]
        invite_id = self._invite_node_id(buttons)
        for btn_cfg in buttons:
            node_id = btn_cfg.get("id")
            node = self._nodes_by_id.get(node_id) if node_id else None
            if node is None:
                continue
            playable = self._node_playable(btn_cfg, buttons)
            node.set_enabled(playable, color=self._theme_color(btn_cfg))
            node.done = self._node_is_done(node_id)
            node.invite = bool(playable and node_id == invite_id)

    def _maybe_focus_invite_after_next(self):
        """After Next from a finished node, center the next invite when the
        profile asks for it. Back never sets the flag.
        """
        app = App.get_running_app()
        want = bool(getattr(app, "map_return_focus_invite", False))
        if app is not None:
            app.map_return_focus_invite = False
        if not want or not app_profile().focus_invite_after_complete():
            return
        scroll = self._scroll
        if scroll is None:
            return
        buttons = self.menu_config["buttons"]
        invite_id = self._invite_node_id(buttons)
        if not invite_id:
            return
        node = self._nodes_by_id.get(invite_id)
        self._focus_node(scroll, node, center=True)

    def _focus_target_node(
        self, invite_id: str | None, focus_id: str | None
    ) -> MapNode | None:
        if focus_id and focus_id in self._nodes_by_id:
            return self._nodes_by_id[focus_id]
        if invite_id and invite_id in self._nodes_by_id:
            return self._nodes_by_id[invite_id]
        return self._first_node

    def _apply_map_focus(self):
        """Scroll restore or invite focus after the screen is current."""
        scroll = self._scroll
        if scroll is None:
            return
        if self._saved_scroll_y is not None and not self._enter_from_menu:
            self._restore_scroll_y(scroll, self._saved_scroll_y)
            return
        buttons = self.menu_config["buttons"]
        invite_id = self._invite_node_id(buttons)
        focus_id = self._resolve_focus_id(invite_id)
        self._focus_node(scroll, self._focus_target_node(invite_id, focus_id))

    def _layout_settings(self):
        layout_cfg = self.menu_config.get("layout") or {}
        positions = layout_cfg.get("positions") or DEFAULT_ZIGZAG
        height_factor = layout_cfg.get(
            "map_height_factor", DEFAULT_MAP_HEIGHT_FACTOR
        )
        trail_color = layout_cfg.get("trail_color", DEFAULT_TRAIL_COLOR)
        return positions, height_factor, trail_color

    def _tile_entries(self):
        entries = self.menu_config.get("background_tiles") or []
        if not entries:
            return None, False
        if isinstance(entries[0], dict):
            return entries, True
        catalog = load_catalog()
        ordered = []
        for tid in entries:
            if tid not in catalog:
                raise ValueError(
                    f"Unknown map tile {tid!r}. Known: {sorted(catalog)}"
                )
            ordered.append(catalog[tid])
        return pin_sun_first(ordered), False

    @staticmethod
    def _rect_size(rect):
        if "w" in rect:
            return (rect["w"], rect["h"])
        return (rect["side"], rect["side"])

    def _build_map(self, *_):
        if self._rebuilding:
            return
        self._rebuilding = True
        try:
            self._build_map_inner()
        finally:
            self._rebuilding = False

    def _build_map_inner(self):
        self.clear_widgets()

        buttons = self.menu_config["buttons"]
        base_positions, height_factor, trail_color = self._layout_settings()

        # Window.width: self.width can still be the default 100 on first open
        # before ScreenManager has laid the screen out.
        screen_width = Window.width
        screen_height = Window.height
        node_radius = UIStyle.node_radius()
        tile_entries, placed = self._tile_entries()
        manual_trail = "positions" in (self.menu_config.get("layout") or {})

        if placed:
            rel_positions = extend_zigzag(base_positions, len(buttons))
            max_ry = max(p[1] for p in rel_positions) if rel_positions else 1.0
            ry_span = max(max_ry, 1.0)
            map_height = screen_height * height_factor * ry_span
            tile_rects = layout_placed(
                tile_entries, load_catalog(), screen_width, map_height
            )
            positions = []
            for rx, ry in rel_positions:
                positions.append((
                    screen_width * rx,
                    map_height * (1 - ry / ry_span),
                ))
        elif tile_entries:
            map_height = screen_height * height_factor
            chosen = tiles_for_map(tile_entries, screen_width, map_height)
            tile_rects = layout_tiles(screen_width, map_height, chosen)
            if manual_trail:
                rel_positions = extend_zigzag(base_positions, len(buttons))
                max_ry = max(p[1] for p in rel_positions) if rel_positions else 1.0
                ry_span = max(max_ry, 1.0)
                positions = []
                for rx, ry in rel_positions:
                    positions.append((
                        screen_width * rx,
                        map_height * (1 - ry / ry_span),
                    ))
            else:
                positions = layout_nodes(
                    len(buttons),
                    tile_rects,
                    screen_width,
                    map_height,
                    node_radius,
                )
        else:
            tile_rects = None
            # Normalize ry into 0..1 span; if generated beyond 1, stretch map height
            rel_positions = extend_zigzag(base_positions, len(buttons))
            max_ry = max(p[1] for p in rel_positions) if rel_positions else 1.0
            ry_span = max(max_ry, 1.0)
            map_height = screen_height * height_factor * ry_span
            positions = []
            for rx, ry in rel_positions:
                positions.append((
                    screen_width * rx,
                    map_height * (1 - ry / ry_span),
                ))

        # Extra air above/below the map content (large nodes need scroll room).
        edge_pad = UIStyle.map_edge_pad()
        map_height += 2 * edge_pad
        if tile_rects:
            for rect in tile_rects:
                rect["y"] += edge_pad
        positions = [(cx, cy + edge_pad) for cx, cy in positions]
        # Fullscreen / kiosk radius: keep square hitboxes from overlapping
        # (left zigzag). Under KRL_KIOSK, also clear the shell EdgeTab strip.
        positions = separate_node_positions(
            positions,
            node_radius,
            screen_width,
            map_height,
            margin_left=map_margin_left(),
        )

        scroll = ScrollView(do_scroll_x=False, size_hint=(1, 1))
        layout = FloatLayout(
            size=(screen_width, map_height),
            size_hint=(1, None),
            height=map_height,
        )
        parallax_max_lag = node_radius * 0.75
        path_width = UIStyle.path_width()
        path_dot_size = UIStyle.path_dot_size()
        path_dot_offset = UIStyle.path_dot_offset()

        bg_graphics = []
        with layout.canvas.before:
            Color(1, 1, 1, 1)
            if tile_rects:
                for rect in tile_rects:
                    bg_graphics.append((
                        rect,
                        Rectangle(
                            source=asset_path(rect["meta"]["image"]),
                            pos=(layout.x + rect["x"], layout.y + rect["y"]),
                            size=self._rect_size(rect),
                        ),
                    ))
            else:
                bg_src = self.menu_config.get(
                    "background",
                    "assets/images/common/select_game_background.png",
                )
                bg_graphics.append((
                    None,
                    Rectangle(
                        source=asset_path(bg_src),
                        pos=layout.pos,
                        size=layout.size,
                    ),
                ))

        def _parallax_lag():
            max_scroll = max(0.0, layout.height - scroll.height)
            scrolled = (1.0 - scroll.scroll_y) * max_scroll
            return min(scrolled * PARALLAX_FACTOR, parallax_max_lag)

        def update_bg(*_):
            lag = _parallax_lag()
            for rect, graphic in bg_graphics:
                if rect is None:
                    graphic.pos = (layout.x, layout.y - lag)
                    graphic.size = layout.size
                else:
                    graphic.pos = (
                        layout.x + rect["x"],
                        layout.y + rect["y"] - lag,
                    )
                    graphic.size = self._rect_size(rect)

        layout.bind(pos=update_bg, size=update_bg)
        scroll.bind(scroll_y=update_bg, size=update_bg)

        with layout.canvas.before:
            for i in range(len(positions) - 1):
                if tile_rects and not placed and not manual_trail:
                    pts = trail_between(
                        positions[i], positions[i + 1], tile_rects, screen_width
                    )
                else:
                    direction = 1 if i % 2 == 0 else -1
                    pts = bezier_points(
                        positions[i], positions[i + 1], direction=direction
                    )

                Color(*trail_color)
                Line(
                    points=pts,
                    width=path_width,
                    cap="round",
                    joint="round",
                )

                for s in range(1, 6):
                    idx = int(s / 6 * (len(pts) // 2)) * 2
                    Color(1, 1, 1, 0.6)
                    Ellipse(
                        pos=(
                            pts[idx] - path_dot_offset,
                            pts[idx + 1] - path_dot_offset,
                        ),
                        size=(path_dot_size, path_dot_size),
                    )

        invite_id = self._invite_node_id(buttons)
        # Stores self._focus_id for the later scroll; the return value is unused here.
        self._resolve_focus_id(invite_id)
        nodes_by_id: dict[str, MapNode] = {}
        first_node = None

        for i, btn_cfg in enumerate(buttons):
            cx, cy = positions[i]
            playable = self._node_playable(btn_cfg, buttons)
            node_id = btn_cfg.get("id")
            invite = bool(playable and node_id and node_id == invite_id)
            done = self._node_is_done(node_id)

            icon_rel = btn_cfg.get("icon")
            node = MapNode(
                color=self._theme_color(btn_cfg),
                enabled=playable,
                radius=node_radius,
                icon=asset_path(f"assets/images/{icon_rel}") if icon_rel else None,
                invite=invite,
                done=done,
                size=(node_radius * 2, node_radius * 2),
                size_hint=(None, None),
                pos=(cx - node_radius, cy - node_radius),
            )
            if first_node is None:
                first_node = node
            if node_id:
                nodes_by_id[node_id] = node

            # Always bind; locked nodes use ButtonBehavior.disabled.
            node.bind(on_release=lambda _, c=btn_cfg: self._handle_action(c))

            layout.add_widget(node)
            node._draw()

        scroll.add_widget(layout)
        self.add_widget(scroll)
        self._scroll = scroll
        self._nodes_by_id = nodes_by_id
        self._first_node = first_node

        # Pre-nav rebuild from start_with_config: skip focus; on_enter applies once.
        if self.manager is not None and self.manager.current != self.name:
            return

        self._apply_map_focus()

    def _scroll_when_ready(self, scroll: ScrollView, apply, tries: int = 12):
        """Run apply once layout has real size; retry without multi-fire jumps."""

        def _go(*_):
            if scroll.parent is None:
                return
            if scroll.height <= 1 or scroll.width <= 1:
                if tries > 0:
                    Clock.schedule_once(
                        lambda *__: self._scroll_when_ready(
                            scroll, apply, tries - 1
                        ),
                        0,
                    )
                return
            apply()

        Clock.schedule_once(_go, 0)

    def _restore_scroll_y(self, scroll: ScrollView, scroll_y: float):
        y = max(0.0, min(1.0, float(scroll_y)))
        # Set immediately so the first painted frame is already correct.
        scroll.scroll_y = y

        def _apply():
            scroll.scroll_y = y

        self._scroll_when_ready(scroll, _apply)

    @staticmethod
    def _scroll_y_center_on(
        content_height: float,
        viewport_height: float,
        node_y: float,
        node_height: float,
    ) -> float:
        """Kivy scroll_y (1=top) so the node centre sits in the viewport centre."""
        max_scroll = float(content_height) - float(viewport_height)
        if max_scroll <= 0:
            return 1.0
        node_cy = float(node_y) + float(node_height) * 0.5
        from_top = float(content_height) - node_cy
        scrolled = from_top - float(viewport_height) * 0.5
        scrolled = max(0.0, min(max_scroll, scrolled))
        return 1.0 - (scrolled / max_scroll)

    def _focus_node(
        self, scroll: ScrollView, node: MapNode | None, *, center: bool = False
    ):
        """Scroll so the chosen node is in view (or centred when center=True)."""
        if node is None:
            return

        def _apply():
            if center and scroll.children:
                content = scroll.children[0]
                scroll.scroll_y = self._scroll_y_center_on(
                    content.height,
                    scroll.height,
                    node.y,
                    node.height,
                )
            else:
                scroll.scroll_to(
                    node, padding=UIStyle.map_edge_pad(), animate=False
                )
            self._saved_scroll_y = scroll.scroll_y

        self._scroll_when_ready(scroll, _apply)

    def _handle_action(self, btn_cfg: dict):
        buttons = (self.menu_config or {}).get("buttons") or []
        if not self._node_playable(btn_cfg, buttons):
            return
        app = App.get_running_app()
        action = btn_cfg["action"]
        self._enter_from_menu = False
        self._focus_id = None
        if self._scroll is not None:
            self._saved_scroll_y = self._scroll.scroll_y
        app.set_progress_context(self._map_id(), btn_cfg.get("id"))

        if action == "stub":
            app.go_to(btn_cfg["target"])
            return

        screen_name = screen_name_for_action(action)
        if screen_name:
            screen = app.sm.get_screen(screen_name)
            if loads_game_config(action):
                screen.start_with_config(load_config(btn_cfg["config"]))
            else:
                screen.start_with_config(btn_cfg)
            app.go_to(screen_name)
            return

        if "screen" in btn_cfg:
            screen_name = btn_cfg["screen"]
            screen = app.sm.get_screen(screen_name)
            if "config" in btn_cfg and hasattr(screen, "start_with_config"):
                cfg = load_config(btn_cfg["config"])
                screen.start_with_config(cfg)
            elif hasattr(screen, "start_with_config"):
                screen.start_with_config(btn_cfg)
            app.go_to(screen_name)
            return

        raise ValueError(f"Unknown menu action: {action!r}")
