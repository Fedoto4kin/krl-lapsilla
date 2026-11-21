"""Unit tests for DragFeed layout — playfield-space arithmetic only."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.drag_feed_layout import (  # noqa: E402
    band_layout_ready,
    clamp_park_pos,
    hit_target_id,
    hit_target_playfield,
    home_rects_in_band,
    homes_distinct,
    park_anchor_on_target,
    point_in_aabb,
    should_sync_home,
    widget_playfield_rect,
)


class TestHomeRectsInBand(unittest.TestCase):
    def test_three_distinct_homes_not_stacked(self):
        homes = home_rects_in_band(16, 40, 768, 200, count=3, spacing=24)
        self.assertIsNotNone(homes)
        positions = [h[0] for h in homes]
        self.assertTrue(homes_distinct(positions))
        self.assertEqual(positions[0], (16.0, 40.0))
        # equal widths
        widths = [h[1][0] for h in homes]
        self.assertAlmostEqual(widths[0], widths[1])
        self.assertAlmostEqual(widths[1], widths[2])
        # third starts after second
        self.assertGreater(positions[2][0], positions[1][0])

    def test_not_ready_until_band_has_size(self):
        self.assertFalse(band_layout_ready(0, 200))
        self.assertIsNone(home_rects_in_band(0, 0, 0, 200, count=3, spacing=12))

    def test_stacked_corner_fails_guard(self):
        self.assertFalse(homes_distinct([(0, 0), (0, 0), (0, 0)]))


class TestHitPlayfield(unittest.TestCase):
    def test_full_card_includes_label_band(self):
        # BoxLayout under playfield: widget.x/y already playfield space
        mouse = SimpleNamespace(x=16, y=280, width=360, height=280)
        cow = SimpleNamespace(x=416, y=280, width=360, height=280)
        self.assertEqual(widget_playfield_rect(mouse), (16.0, 280.0, 360.0, 280.0))

        targets = [("mouse", mouse), ("cow", cow)]
        # over image
        self.assertEqual(hit_target_playfield((100, 420), targets), "mouse")
        # over label (bottom of card)
        self.assertEqual(hit_target_playfield((100, 300), targets), "mouse")
        self.assertEqual(hit_target_playfield((500, 300), targets), "cow")
        self.assertIsNone(hit_target_playfield((390, 300), targets))

    def test_point_in_aabb_edges(self):
        aabb = (100.0, 100.0, 200.0, 280.0)
        self.assertTrue(point_in_aabb(100, 100, aabb))
        self.assertTrue(point_in_aabb(300, 380, aabb))
        self.assertFalse(point_in_aabb(99, 200, aabb))

    def test_hit_target_id_order(self):
        targets = [
            ("a", (0.0, 0.0, 100.0, 100.0)),
            ("b", (50.0, 0.0, 100.0, 100.0)),
        ]
        self.assertEqual(hit_target_id((60, 50), targets), "a")


class TestPark(unittest.TestCase):
    def test_anchor_right_of_label(self):
        self.assertEqual(
            park_anchor_on_target(16, 280, 200, 300, pad_y=8),
            (16 + 140.0, 288.0),
        )

    def test_clamp(self):
        self.assertEqual(
            clamp_park_pos(900, 900, 96, 800, 600, margin=4),
            (700.0, 500.0),
        )


class TestShouldSync(unittest.TestCase):
    def test_blocks_drag_and_placed(self):
        self.assertTrue(should_sync_home(dragging=False, placed=False))
        self.assertFalse(should_sync_home(dragging=True, placed=False))
        self.assertFalse(should_sync_home(dragging=False, placed=True))


class TestRegressionGuards(unittest.TestCase):
    def test_homes_from_band_never_collapse_to_one_corner(self):
        homes = home_rects_in_band(20, 50, 700, 180, count=3, spacing=16)
        self.assertIsNotNone(homes)
        self.assertTrue(homes_distinct([h[0] for h in homes]))
        # none stuck at playfield origin except possibly first if band starts at 0
        self.assertNotEqual(homes[1][0], homes[0][0])
        self.assertNotEqual(homes[2][0], homes[1][0])


if __name__ == "__main__":
    unittest.main()
