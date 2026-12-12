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
    FOOD_MAP_ID,
    MISTAKE_CHANCE,
    DemoController,
)
from paths import load_config  # noqa: E402
from services.progress_service import (  # noqa: E402
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_NOT_STARTED,
)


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
        app.progress = None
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

    def test_stop_restores_stashed_food_progress(self):
        app = MagicMock()
        app.demo_badge = None
        progress = MagicMock()
        app.progress = progress
        app.sm = None
        demo = DemoController(app)
        demo.active = True
        demo._exit_bound = True
        demo._progress_snapshot = {
            "explore": STATUS_DONE,
            "match": STATUS_IN_PROGRESS,
        }
        with patch("services.demo_controller.Window"):
            demo.stop()
        progress.restore_map.assert_called_once_with(
            FOOD_MAP_ID,
            {"explore": STATUS_DONE, "match": STATUS_IN_PROGRESS},
        )
        self.assertIsNone(demo._progress_snapshot)

    def test_stash_captures_food_map_only(self):
        app = MagicMock()
        progress = MagicMock()
        progress.snapshot_map.return_value = {"explore": STATUS_DONE}
        app.progress = progress
        demo = DemoController(app)
        demo._stash_user_progress()
        progress.snapshot_map.assert_called_once_with(FOOD_MAP_ID)
        self.assertEqual(demo._progress_snapshot, {"explore": STATUS_DONE})
        self.assertEqual(
            demo._progress_snapshot.get("explore"), STATUS_DONE
        )
        self.assertNotEqual(
            demo._progress_snapshot.get("match", STATUS_NOT_STARTED),
            STATUS_DONE,
        )

    def test_start_pauses_idle_before_navigation(self):
        app = MagicMock()
        idle = MagicMock()
        order = []
        idle.pause.side_effect = lambda: order.append("pause")
        app.idle = idle
        app.demo_badge = None
        app.progress = None

        def enter_main_menu():
            order.append("enter_main_menu")

        app.enter_main_menu.side_effect = enter_main_menu
        demo = DemoController(app)
        with patch("services.demo_controller.Window"), patch(
            "services.demo_controller.load_config",
            return_value={"id": "food", "buttons": []},
        ), patch.object(demo, "_open_food_map"), patch.object(
            demo, "_schedule"
        ), patch.object(demo, "bind_exit"):
            demo.start()
        self.assertEqual(order[:2], ["pause", "enter_main_menu"])
        idle.pause.assert_called_once()
        idle.resume.assert_not_called()
        app.go_home.assert_not_called()

    def test_stop_resumes_idle(self):
        app = MagicMock()
        idle = MagicMock()
        app.idle = idle
        app.demo_badge = None
        app.progress = None
        app.sm = None
        demo = DemoController(app)
        demo.active = True
        demo._exit_bound = True
        with patch("services.demo_controller.Window"):
            demo.stop()
        idle.resume.assert_called_once()


if __name__ == "__main__":
    unittest.main()
