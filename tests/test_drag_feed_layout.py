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
    clamp_park_to_rect,
    hit_target_id,
    hit_target_playfield,
    home_rects_in_band,
    homes_distinct,
    illustration_park_rect,
    park_anchor_on_target,
    park_size_for_target,
    point_in_aabb,
    resolve_park_pos,
    should_sync_home,
    widget_playfield_rect,
)
from widgets.ui_style import UIStyle  # noqa: E402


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
    def test_anchor_centers_icon_on_drawing(self):
        # Bottom-left so icon center sits at lower-right of the AABB.
        park = 80.0
        lx, ly = park_anchor_on_target(
            16, 280, 200, 300, park_size=park, frac_x=0.70, frac_y=0.22
        )
        self.assertAlmostEqual(lx, 16 + 200 * 0.70 - park / 2)
        self.assertAlmostEqual(ly, 280 + 300 * 0.22 - park / 2)

    def test_clamp(self):
        self.assertEqual(
            clamp_park_pos(900, 900, 96, 800, 600, margin=40),
            (664.0, 464.0),
        )

    def test_clamp_park_to_rect_keeps_icon_on_art(self):
        # Soft clamp when the icon fits: pull a far point back onto the art.
        rect = (280.0, 340.0, 240.0, 320.0)
        park = 96.0
        lx, ly = clamp_park_to_rect(500.0, 300.0, park, rect)
        self.assertGreaterEqual(lx, rect[0])
        self.assertGreaterEqual(ly, rect[1])
        self.assertLessEqual(lx + park, rect[0] + rect[2])
        self.assertLessEqual(ly + park, rect[1] + rect[3])

    def test_clamp_park_to_rect_no_force_center_when_oversized(self):
        # Compact window: park > drawing. Old clamp forced mid-body.
        rect = (100.0, 200.0, 80.0, 100.0)
        park = 96.0
        anchored = 100.0 + 80 * 0.70 - park / 2
        lx, ly = clamp_park_to_rect(anchored, 210.0, park, rect)
        # Keep the right-biased anchor; do not snap to rect center.
        self.assertAlmostEqual(lx, anchored)
        self.assertGreater(lx + park / 2, rect[0] + rect[2] * 0.55)

    def test_park_size_scales_with_target(self):
        # Compact window ≈ old fixed finish size.
        self.assertAlmostEqual(
            park_size_for_target(180, 220, frac=0.40, min_px=56, max_px=280),
            72.0,
        )
        # Fullscreen subject/animal drawing grows → parked icon grows.
        self.assertAlmostEqual(
            park_size_for_target(500, 560, frac=0.42, min_px=56, max_px=280),
            210.0,
        )
        self.assertAlmostEqual(
            park_size_for_target(100, 100, frac=0.40, min_px=56, max_px=280),
            56.0,
        )

    def test_illustration_rect_prefers_drawn_image(self):
        img = SimpleNamespace(
            norm_image_size=(240.0, 320.0),
            center_x=400.0,
            center_y=500.0,
        )
        target = SimpleNamespace(_img=img, x=0.0, y=200.0, width=800.0, height=400.0)
        self.assertEqual(
            illustration_park_rect(target),
            (280.0, 340.0, 240.0, 320.0),
        )

    def test_illustration_rect_falls_back_to_widget(self):
        target = SimpleNamespace(x=16.0, y=280.0, width=200.0, height=300.0)
        self.assertEqual(
            illustration_park_rect(target),
            (16.0, 280.0, 200.0, 300.0),
        )

    def test_match_park_stays_on_centered_animal(self):
        # Full-width subject; drawn animal is centered ~240px wide.
        img = SimpleNamespace(
            norm_image_size=(240.0, 320.0),
            center_x=400.0,
            center_y=500.0,
        )
        target = SimpleNamespace(_img=img, x=0.0, y=200.0, width=800.0, height=400.0)
        tx, ty, tw, th = illustration_park_rect(target)
        park = 80.0
        lx, ly = park_anchor_on_target(
            tx, ty, tw, th, park_size=park, frac_x=0.70, frac_y=0.22
        )
        lx, ly = clamp_park_to_rect(lx, ly, park, (tx, ty, tw, th))
        # Must sit on the drawing, not at 0.70 of the full row (~560).
        self.assertGreaterEqual(lx, tx)
        self.assertLess(lx + park, tx + tw + 0.1)
        self.assertGreaterEqual(ly, ty)
        self.assertLess(ly + park, ty + th + 0.1)
        # Center of icon lower-right of the animal art (drag-style, not mid-body).
        self.assertAlmostEqual(lx + park / 2, tx + tw * 0.70)
        self.assertAlmostEqual(ly + park / 2, ty + th * 0.22)
        self.assertGreater(lx + park / 2, tx + tw * 0.55)

    def test_uistyle_park_anchor_locked_right_of_feet(self):
        """Regression lock: match/drag/finale share right-of-feet park (not mid-body)."""
        self.assertAlmostEqual(float(UIStyle.PARK_FRAC_X), 0.70)
        self.assertAlmostEqual(float(UIStyle.PARK_FRAC_Y), 0.22)
        # Guard against the mid-body regression (0.52) on compact windows.
        self.assertGreater(float(UIStyle.PARK_FRAC_X), 0.60)
        self.assertLess(float(UIStyle.PARK_FRAC_Y), 0.35)

        img = SimpleNamespace(
            norm_image_size=(240.0, 320.0),
            center_x=400.0,
            center_y=500.0,
        )
        target = SimpleNamespace(_img=img, x=0.0, y=200.0, width=800.0, height=400.0)
        tx, ty, tw, th = illustration_park_rect(target)
        park = park_size_for_target(
            tw,
            th,
            frac=float(UIStyle.PARK_FRAC),
            min_px=float(UIStyle.PARK_SIZE_MIN),
            max_px=float(UIStyle.PARK_SIZE_MAX),
        )
        lx, ly = park_anchor_on_target(
            tx,
            ty,
            tw,
            th,
            park_size=park,
            frac_x=float(UIStyle.PARK_FRAC_X),
            frac_y=float(UIStyle.PARK_FRAC_Y),
        )
        lx, ly = clamp_park_to_rect(lx, ly, park, (tx, ty, tw, th))
        cx = lx + park / 2
        cy = ly + park / 2
        self.assertAlmostEqual(cx, tx + tw * float(UIStyle.PARK_FRAC_X))
        self.assertAlmostEqual(cy, ty + th * float(UIStyle.PARK_FRAC_Y))
        self.assertGreater(cx, tx + tw * 0.55)

    def test_left_of_three_slots_park_stays_in_column(self):
        """Settle/drag 3-up: left slot must not spill the icon into middle."""
        gap = 20.0
        col_w, col_h = 160.0, 280.0
        left_x, left_y = 40.0, 300.0
        middle_left = left_x + col_w + gap
        # Narrow drawing + large min park — old path hung past the slot.
        img = SimpleNamespace(
            norm_image_size=(90.0, 120.0),
            center_x=left_x + col_w * 0.5,
            center_y=left_y + col_h * 0.55,
        )
        left = SimpleNamespace(
            _img=img, x=left_x, y=left_y, width=col_w, height=col_h
        )
        (lx, ly), park = resolve_park_pos(
            left,
            park_frac=0.42,
            park_min=56.0,
            park_max=280.0,
            frac_x=0.70,
            frac_y=0.22,
            layer_w=800.0,
            layer_h=600.0,
            edge_margin=40.0,
        )
        self.assertLessEqual(lx + park, middle_left + 0.05)
        self.assertGreaterEqual(lx, left_x - 0.05)
        self.assertGreaterEqual(ly, left_y - 0.05)
        self.assertLessEqual(ly + park, left_y + col_h + 0.05)
        # Still right-biased inside the left column (not mid-body of screen).
        self.assertGreater(lx + park / 2, left_x + col_w * 0.40)

    def _right_slot_target(self, *, n_cols, layer_w, layer_h, side_pad, right_pad, gap):
        """Rightmost column target with a wide drawing near the screen edge."""
        content_w = float(layer_w) - float(side_pad) - float(right_pad)
        col_w = (content_w - float(gap) * (n_cols - 1)) / float(n_cols)
        col_h = float(layer_h) * 0.40
        left_x = float(side_pad) + (n_cols - 1) * (col_w + float(gap))
        left_y = float(layer_h) * 0.12
        art_w, art_h = col_w * 0.55, col_h * 0.75
        img = SimpleNamespace(
            norm_image_size=(art_w, art_h),
            center_x=left_x + col_w * 0.5,
            center_y=left_y + col_h * 0.55,
        )
        return SimpleNamespace(
            _img=img, x=left_x, y=left_y, width=col_w, height=col_h
        )

    def _assert_right_of_feet_park(self, target, layer_w, layer_h):
        tx, ty, tw, th = illustration_park_rect(target)
        (lx, ly), park = resolve_park_pos(
            target,
            park_frac=float(UIStyle.PARK_FRAC),
            park_min=float(UIStyle.PARK_SIZE_MIN),
            park_max=float(UIStyle.PARK_SIZE_MAX),
            frac_x=float(UIStyle.PARK_FRAC_X),
            frac_y=float(UIStyle.PARK_FRAC_Y),
            layer_w=layer_w,
            layer_h=layer_h,
            edge_margin=float(UIStyle.PARK_EDGE_MARGIN),
        )
        cx = lx + park / 2
        # Must stay on-screen and right-biased — not shoved to mid-body by clamp.
        self.assertGreaterEqual(lx, float(UIStyle.PARK_EDGE_MARGIN) - 0.05)
        self.assertLessEqual(
            lx + park, float(layer_w) - float(UIStyle.PARK_EDGE_MARGIN) + 0.05
        )
        self.assertGreater(cx, tx + tw * 0.55)
        self.assertAlmostEqual(
            cx, tx + tw * float(UIStyle.PARK_FRAC_X), delta=max(8.0, tw * 0.08)
        )
        self.assertAlmostEqual(
            ly + park / 2,
            ty + th * float(UIStyle.PARK_FRAC_Y),
            delta=max(8.0, th * 0.08),
        )

    def test_right_of_two_slots_kiosk_keeps_feet_anchor(self):
        for layer_w, layer_h in ((1920.0, 1080.0), (2560.0, 1440.0)):
            target = self._right_slot_target(
                n_cols=2,
                layer_w=layer_w,
                layer_h=layer_h,
                side_pad=float(UIStyle.SAFE_SPACE_SIDE),
                right_pad=float(UIStyle.SAFE_SPACE_RIGHT),
                gap=float(UIStyle.SPACING_LG),
            )
            with self.subTest(size=(layer_w, layer_h)):
                self._assert_right_of_feet_park(target, layer_w, layer_h)

    def test_right_of_three_slots_kiosk_keeps_feet_anchor(self):
        for layer_w, layer_h in ((1920.0, 1080.0), (2560.0, 1440.0)):
            target = self._right_slot_target(
                n_cols=3,
                layer_w=layer_w,
                layer_h=layer_h,
                side_pad=float(UIStyle.SAFE_SPACE_SIDE),
                right_pad=float(UIStyle.SAFE_SPACE_RIGHT),
                gap=float(UIStyle.SPACING_LG),
            )
            with self.subTest(size=(layer_w, layer_h)):
                self._assert_right_of_feet_park(target, layer_w, layer_h)

    def test_right_slot_shrinks_instead_of_shifting_when_tight(self):
        """Tiny right pad: old clamp slid park left; now shrink keeps frac_x."""
        layer_w, layer_h = 800.0, 600.0
        # Slot flush to the right margin — preferred 0.70 anchor would overflow.
        col_w, col_h = 180.0, 260.0
        left_x = layer_w - 40.0 - col_w
        left_y = 80.0
        art_w, art_h = 140.0, 200.0
        img = SimpleNamespace(
            norm_image_size=(art_w, art_h),
            center_x=left_x + col_w * 0.5,
            center_y=left_y + col_h * 0.55,
        )
        target = SimpleNamespace(
            _img=img, x=left_x, y=left_y, width=col_w, height=col_h
        )
        tx, _, tw, _ = illustration_park_rect(target)
        (lx, _), park = resolve_park_pos(
            target,
            park_frac=0.42,
            park_min=40.0,
            park_max=280.0,
            frac_x=0.70,
            frac_y=0.22,
            layer_w=layer_w,
            layer_h=layer_h,
            edge_margin=40.0,
        )
        cx = lx + park / 2
        self.assertGreater(cx, tx + tw * 0.55)
        self.assertAlmostEqual(cx, tx + tw * 0.70, delta=max(6.0, tw * 0.10))
        # Must have shrunk below the uncapped frac size to keep the anchor.
        uncapped = min(art_w, art_h) * 0.42
        self.assertLess(park, uncapped + 0.05)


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
