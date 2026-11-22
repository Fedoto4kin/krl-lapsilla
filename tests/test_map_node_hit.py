"""Map node hitboxes stay non-overlapping squares on fullscreen radii."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screens.menu.map_tiles import separate_node_positions  # noqa: E402
from widgets.map_node import MapNode  # noqa: E402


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
        min_gap = 2 * r * 1.02
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                dx = abs(out[j][0] - out[i][0])
                dy = abs(out[j][1] - out[i][1])
                self.assertTrue(
                    dx >= min_gap or dy >= min_gap,
                    f"nodes {i},{j} still overlap: dx={dx:.1f} dy={dy:.1f}",
                )

    def test_keeps_already_clear_positions(self):
        r = 96
        positions = [(200.0, 200.0), (500.0, 500.0)]
        out = separate_node_positions(positions, r, map_w=800, map_h=800)
        self.assertEqual(out, positions)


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
        node._draw()
        # Green rim from STATUS_COLORS.done
        self.assertAlmostEqual(node._rim_color.r, 0.28, places=2)
        self.assertAlmostEqual(node._check_color.a, 1.0, places=2)


if __name__ == "__main__":
    unittest.main()
