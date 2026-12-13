"""Map node hitboxes stay non-overlapping squares on fullscreen / kiosk."""

from __future__ import annotations

import importlib
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from kivy.metrics import dp  # noqa: E402

from screens.menu.map_tiles import separate_node_positions  # noqa: E402
from widgets.lock_mark import lock_mark_texture  # noqa: E402
from widgets.map_node import MapNode  # noqa: E402
from widgets.ui_style import UIStyle  # noqa: E402
from widgets.yes_mark import YES_MARK_RGB, yes_mark_texture  # noqa: E402

# Mirrors UIStyle.node_radius / map_edge_pad without needing a Window.
# density=1 (typical museum panel under KRL_KIOSK desktop fullscreen).
NODE_RADIUS_FRAC = 0.12
NODE_RADIUS_MIN = 56.0
NODE_RADIUS_MAX = 180.0
DEFAULT_MAP_HEIGHT_FACTOR = 1.9
# Sibling krl-kiosk-shell EdgeTab (runtime_settings.KIOSK_SHELL_TAB_PX).
KIOSK_SHELL_TAB_PX = 42.0

# Windowed / laptop sizes.
RESOLUTIONS = (
    (800, 600),
    (1280, 720),
    (1366, 768),
    (1500, 844),
    (1920, 1080),
    (2560, 1440),
)

# Museum stand: KRL_KIOSK → SDL FULLSCREEN_DESKTOP (native panel size).
KIOSK_RESOLUTIONS = (
    (1280, 800),   # small landscape tablet / panel
    (1920, 1080),  # common kiosk monitor
    (1920, 1200),
    (2560, 1440),
    (3840, 2160),  # 4K stand — radius still capped at NODE_RADIUS_MAX
)


def _node_radius(width: float) -> float:
    return min(max(width * NODE_RADIUS_FRAC, NODE_RADIUS_MIN), NODE_RADIUS_MAX)


def _aabb_clear(positions, radius) -> list[tuple[int, int, float, float]]:
    """Return overlapping pairs as (i, j, dx, dy); empty means all clear."""
    min_gap = 2.0 * float(radius) * 1.02
    bad = []
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            dx = abs(positions[j][0] - positions[i][0])
            dy = abs(positions[j][1] - positions[i][1])
            if dx < min_gap and dy < min_gap:
                bad.append((i, j, dx, dy))
    return bad


def _trail_positions(
    rel_positions,
    width,
    height,
    height_factor=DEFAULT_MAP_HEIGHT_FACTOR,
    margin_left=0.0,
):
    """Same math as GameSelectScreen._build_map_inner for layout.positions."""
    r = _node_radius(width)
    max_ry = max(p[1] for p in rel_positions) if rel_positions else 1.0
    ry_span = max(max_ry, 1.0)
    edge_pad = r * 0.5
    map_h = height * height_factor * ry_span + 2 * edge_pad
    positions = [
        (width * rx, map_h * (1.0 - ry / ry_span) + edge_pad)
        for rx, ry in rel_positions
    ]
    out = separate_node_positions(
        positions,
        r,
        width,
        map_h,
        margin_left=margin_left,
    )
    return out, r, map_h


def _load_map_positions(name: str):
    path = REPO_ROOT / "app" / "configs" / "menus" / f"{name}_games_map.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    layout = data.get("layout") or {}
    return layout["positions"], layout.get(
        "map_height_factor", DEFAULT_MAP_HEIGHT_FACTOR
    )


def _assert_trail_clear(
    test: unittest.TestCase,
    map_name: str,
    sizes,
    *,
    margin_left: float = 0.0,
    shell_tab: float = 0.0,
):
    rel, height_factor = _load_map_positions(map_name)
    for width, height in sizes:
        with test.subTest(map=map_name, size=f"{width}x{height}"):
            out, r, map_h = _trail_positions(
                rel,
                width,
                height,
                height_factor,
                margin_left=margin_left,
            )
            bad = _aabb_clear(out, r)
            test.assertEqual(
                bad,
                [],
                f"{map_name} @{width}x{height} r={r:.0f} map_h={map_h:.0f} "
                f"margin_left={margin_left} overlaps={bad}",
            )
            x_lo = r + margin_left
            for i, (cx, cy) in enumerate(out):
                test.assertGreaterEqual(cx, x_lo - 1e-6, f"node {i} x")
                test.assertLessEqual(cx, width - r + 1e-6, f"node {i} x")
                test.assertGreaterEqual(cy, r - 1e-6, f"node {i} y")
                test.assertLessEqual(cy, map_h - r + 1e-6, f"node {i} y")
                # Square AABB must not sit under the always-on-top shell tab.
                if shell_tab > 0:
                    test.assertGreaterEqual(
                        cx - r,
                        shell_tab - 1e-6,
                        f"node {i} AABB under shell tab "
                        f"(left={cx - r:.1f}, tab={shell_tab})",
                    )


class SeparateNodePositionsTests(unittest.TestCase):
    def test_separates_aabb_overlap_like_baby_fullscreen(self):
        # Baby map nodes 0–1 at ~1500×844 with r=180 (AABB overlapped).
        r = 180
        positions = [
            (705.0, 1533.0),
            (420.0, 1261.0),
            (915.0, 940.0),
        ]
        out = separate_node_positions(positions, r, map_w=1500, map_h=1784)
        self.assertEqual(_aabb_clear(out, r), [])

    def test_keeps_already_clear_positions(self):
        r = 96
        positions = [(200.0, 200.0), (500.0, 500.0)]
        out = separate_node_positions(positions, r, map_w=800, map_h=800)
        self.assertEqual(out, positions)

    def test_clamp_created_food_overlap_is_cleared(self):
        """Regression: top clamp used to invent food 0–1 overlap and exit."""
        # Pre-clamp centers as GameSelectScreen builds them at 1500×844.
        r = 180
        positions = [
            (705.0, 1695.0),
            (945.0, 1249.0),
            (420.0, 1017.0),
            (900.0, 696.0),
            (465.0, 251.0),
        ]
        out = separate_node_positions(positions, r, map_w=1500, map_h=1784)
        bad = _aabb_clear(out, r)
        self.assertEqual(bad, [], f"still overlapping: {bad}")
        # Top node must stay on-map.
        self.assertLessEqual(out[0][1], 1784 - r)

    def test_pinned_top_node_gives_gap_to_neighbour(self):
        r = 100
        # Lower node too close under a top-pinned centre.
        positions = [(200.0, 500.0), (200.0, 350.0)]
        out = separate_node_positions(positions, r, map_w=400, map_h=600)
        self.assertEqual(_aabb_clear(out, r), [])
        self.assertAlmostEqual(out[0][1], 600 - r, places=5)

    def test_margin_left_keeps_aabb_off_shell_tab(self):
        r = 180
        # Separation would otherwise push the left node to x=r (AABB under tab).
        positions = [(200.0, 900.0), (400.0, 700.0), (900.0, 500.0)]
        out = separate_node_positions(
            positions,
            r,
            map_w=1500,
            map_h=1200,
            margin_left=KIOSK_SHELL_TAB_PX,
        )
        self.assertEqual(_aabb_clear(out, r), [])
        for cx, _cy in out:
            self.assertGreaterEqual(cx - r, KIOSK_SHELL_TAB_PX - 1e-6)
            self.assertGreaterEqual(cx, r + KIOSK_SHELL_TAB_PX - 1e-6)


class TrailHitboxResolutionTests(unittest.TestCase):
    """Full trail layouts from menu JSON across common window sizes."""

    def test_food_trail_clear_at_all_resolutions(self):
        _assert_trail_clear(self, "food", RESOLUTIONS)

    def test_baby_trail_clear_at_all_resolutions(self):
        _assert_trail_clear(self, "baby", RESOLUTIONS)

    def test_home_trail_clear_at_all_resolutions(self):
        _assert_trail_clear(self, "home", RESOLUTIONS)


class KioskTrailHitboxTests(unittest.TestCase):
    """KRL_KIOSK=1: fullscreen panel + shell EdgeTab left inset."""

    def test_food_trail_clear_on_kiosk_panels(self):
        _assert_trail_clear(
            self,
            "food",
            KIOSK_RESOLUTIONS,
            margin_left=KIOSK_SHELL_TAB_PX,
            shell_tab=KIOSK_SHELL_TAB_PX,
        )

    def test_baby_trail_clear_on_kiosk_panels(self):
        _assert_trail_clear(
            self,
            "baby",
            KIOSK_RESOLUTIONS,
            margin_left=KIOSK_SHELL_TAB_PX,
            shell_tab=KIOSK_SHELL_TAB_PX,
        )

    def test_home_trail_clear_on_kiosk_panels(self):
        _assert_trail_clear(
            self,
            "home",
            KIOSK_RESOLUTIONS,
            margin_left=KIOSK_SHELL_TAB_PX,
            shell_tab=KIOSK_SHELL_TAB_PX,
        )

    def test_map_margin_left_follows_kiosk_flag(self):
        import runtime_settings as rs

        with patch.dict(os.environ, {"KRL_KIOSK": "1"}, clear=False):
            for key in (
                "KRL_IDLE",
                "KRL_FULLSCREEN",
                "KRL_HIDE_CURSOR",
                "KRL_FULLSCREEN_EXCLUSIVE",
            ):
                os.environ.pop(key, None)
            rs = importlib.reload(rs)
        self.assertEqual(rs.map_margin_left(), float(rs.KIOSK_SHELL_TAB_PX))

        with patch.dict(os.environ, {}, clear=False):
            for key in (
                "KRL_KIOSK",
                "KRL_IDLE",
                "KRL_FULLSCREEN",
                "KRL_HIDE_CURSOR",
                "KRL_FULLSCREEN_EXCLUSIVE",
            ):
                os.environ.pop(key, None)
            rs = importlib.reload(rs)
        self.assertEqual(rs.map_margin_left(), 0.0)


class MapNodeDoneTests(unittest.TestCase):
    def test_done_node_builds_without_error(self):
        node = MapNode(
            color=[0.5, 0.4, 0.3, 1],
            enabled=True,
            radius=48,
            done=True,
            size=(96, 96),
            size_hint=(None, None),
        )
        self.assertTrue(node.done)
        node.pos = (10, 20)
        node._draw()
        # Rim matches yes.svg; the asset sits inside the disc.
        self.assertAlmostEqual(node._rim_color.r, YES_MARK_RGB[0], places=3)
        self.assertAlmostEqual(node._rim_color.g, YES_MARK_RGB[1], places=3)
        self.assertAlmostEqual(node._rim_color.b, YES_MARK_RGB[2], places=3)
        self.assertAlmostEqual(node._check_color.a, 1.0, places=2)
        self.assertIs(node._check.texture, yes_mark_texture())
        side = node._check.size[0]
        self.assertGreater(side, 0)
        self.assertAlmostEqual(node._check.size[1], side, places=2)
        r = node.radius
        cx, cy = node.x + r, node.y + r
        left, low = node._check.pos
        for px, py in (
            (left, low),
            (left + side, low),
            (left, low + side),
            (left + side, low + side),
        ):
            dist = ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5
            self.assertLessEqual(dist, r + 0.6)
        node.done = False
        node._draw()
        self.assertEqual(node._check_color.a, 0)
        self.assertEqual(list(node._check.size), [0, 0])

    def test_set_enabled_toggles_lock_wash(self):
        node = MapNode(
            color=[0.11, 0.62, 0.46, 1],
            enabled=True,
            radius=40,
            size=(80, 80),
            size_hint=(None, None),
        )
        node.set_enabled(False)
        self.assertFalse(node.enabled)
        self.assertTrue(node.disabled)
        self.assertAlmostEqual(node.node_color[0], 0.65, places=2)
        node._draw()
        self.assertGreater(node._lock_color.a, 0.5)
        self.assertIs(node._lock.texture, lock_mark_texture())
        # Lock sits on the same lower-right badge as the done checkmark.
        r = node.radius
        cx, cy = node.x + r, node.y + r
        bx, by, _ = MapNode._badge_anchor(cx, cy, r)
        lock_side = UIStyle.lock_side(r)
        outline = lock_side + 2 * dp(1)
        self.assertAlmostEqual(node._lock.size[0], lock_side, places=2)
        self.assertAlmostEqual(node._lock.pos[0], bx - lock_side * 0.5, places=2)
        self.assertAlmostEqual(node._lock.pos[1], by - lock_side * 0.5, places=2)
        self.assertAlmostEqual(node._lock_outline.size[0], outline, places=2)
        self.assertGreater(node._lock_outline_color.a, 0.5)
        self.assertGreater(bx, cx)
        self.assertLess(by, cy)
        node.set_enabled(True)
        self.assertTrue(node.enabled)
        self.assertFalse(node.disabled)
        self.assertAlmostEqual(node.node_color[0], 0.11, places=2)
        node._draw()
        self.assertEqual(node._lock_color.a, 0)
        self.assertEqual(list(node._lock.size), [0, 0])
        self.assertEqual(node._lock_outline_color.a, 0)
        self.assertEqual(list(node._lock_outline.size), [0, 0])


if __name__ == "__main__":
    unittest.main()
