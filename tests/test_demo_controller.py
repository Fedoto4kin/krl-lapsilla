"""DemoController: trail config, inject flag, stop without Kivy UI loop."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.demo_controller import (  # noqa: E402
    FOOD_MAP_CONFIG,
    MISTAKE_CHANCE,
    DemoController,
)
from paths import load_config  # noqa: E402


class DemoControllerTests(unittest.TestCase):
    def test_food_map_trail_order(self):
        cfg = load_config(FOOD_MAP_CONFIG)
        self.assertEqual(cfg["id"], "food")
        ids = [b["id"] for b in cfg["buttons"]]
        self.assertEqual(
            ids, ["explore", "match", "reverse", "drag", "finish"]
        )

    def test_inject_context_toggles_flag(self):
        app = MagicMock()
        demo = DemoController(app)
        self.assertFalse(demo.injecting)
        with demo._inject():
            self.assertTrue(demo.injecting)
        self.assertFalse(demo.injecting)

    def test_stop_is_idempotent_when_inactive(self):
        app = MagicMock()
        demo = DemoController(app)
        demo.stop()
        self.assertFalse(demo.active)
        self.assertFalse(demo._exit_bound)

    def test_stop_clears_active_and_hides_badge(self):
        app = MagicMock()
        badge = MagicMock()
        app.demo_badge = badge
        demo = DemoController(app)
        demo.active = True
        demo._exit_bound = True
        with patch("services.demo_controller.Window") as window:
            demo.stop()
        self.assertFalse(demo.active)
        self.assertFalse(demo._exit_bound)
        badge.hide.assert_called_once()
        window.unbind.assert_called_once()

    def test_mistake_chance_is_fifteen_percent(self):
        self.assertAlmostEqual(MISTAKE_CHANCE, 0.15)


if __name__ == "__main__":
    unittest.main()
