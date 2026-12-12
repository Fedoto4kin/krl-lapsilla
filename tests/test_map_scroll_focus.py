"""Map scroll helper: center invite after Next on non-kiosk builds."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screens.menu.game_select_screen import GameSelectScreen  # noqa: E402


class MapScrollFocusTests(unittest.TestCase):
    def test_center_mid_content(self):
        # Content 2000, viewport 500, node at mid → scroll near 0.5.
        y = GameSelectScreen._scroll_y_center_on(2000, 500, 875, 250)
        self.assertAlmostEqual(y, 0.5, places=3)

    def test_center_near_top_clamps(self):
        y = GameSelectScreen._scroll_y_center_on(2000, 500, 1800, 100)
        self.assertEqual(y, 1.0)

    def test_center_near_bottom_clamps(self):
        y = GameSelectScreen._scroll_y_center_on(2000, 500, 50, 100)
        self.assertEqual(y, 0.0)

    def test_short_content_stays_top(self):
        y = GameSelectScreen._scroll_y_center_on(400, 500, 100, 80)
        self.assertEqual(y, 1.0)


if __name__ == "__main__":
    unittest.main()
