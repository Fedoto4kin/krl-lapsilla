"""IdleService: screen policy and timer fire without full UI loop."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.idle_service import (  # noqa: E402
    ACTION_BACK,
    ACTION_HOME,
    DEFAULT_GAME_IDLE_SEC,
    DEFAULT_MENU_IDLE_SEC,
    IdleService,
    idle_action,
    idle_timeout,
)


class IdlePolicyTests(unittest.TestCase):
    def test_home_does_nothing(self):
        self.assertIsNone(idle_action("main_menu"))
        self.assertIsNone(idle_action(None))
        self.assertIsNone(idle_timeout("main_menu"))

    def test_map_and_stub_go_home(self):
        self.assertEqual(idle_action("game_select"), ACTION_HOME)
        self.assertEqual(idle_action("stub_home"), ACTION_HOME)
        self.assertEqual(idle_timeout("game_select"), DEFAULT_MENU_IDLE_SEC)

    def test_games_go_back(self):
        for name in ("match_game", "explore", "drag_feed", "pair_review"):
            self.assertEqual(idle_action(name), ACTION_BACK)
            self.assertEqual(idle_timeout(name), DEFAULT_GAME_IDLE_SEC)

    def test_custom_timeouts(self):
        self.assertEqual(
            idle_timeout("game_select", menu_sec=30, game_sec=90), 30
        )
        self.assertEqual(
            idle_timeout("explore", menu_sec=30, game_sec=90), 90
        )


class IdleServiceTests(unittest.TestCase):
    def setUp(self):
        self.app = MagicMock()
        self.app.sm.current = "game_select"
        self.app.demo = MagicMock(active=False)
        self.clock = MagicMock()
        self.scheduled = []

        def schedule_once(cb, delay):
            ev = MagicMock()
            self.scheduled.append((cb, delay, ev))
            return ev

        self.clock.schedule_once.side_effect = schedule_once

    def _svc(self, **kwargs):
        return IdleService(
            self.app, clock=self.clock, enabled=True, **kwargs
        )

    def test_bump_schedules_menu_timeout(self):
        svc = self._svc()
        with patch("services.idle_service.Window"):
            svc._bound = True
            svc.bump()
        self.assertEqual(len(self.scheduled), 1)
        self.assertEqual(self.scheduled[0][1], DEFAULT_MENU_IDLE_SEC)

    def test_bump_schedules_game_timeout(self):
        self.app.sm.current = "match_game"
        svc = self._svc()
        with patch("services.idle_service.Window"):
            svc._bound = True
            svc.bump()
        self.assertEqual(self.scheduled[0][1], DEFAULT_GAME_IDLE_SEC)

    def test_bump_skips_on_home(self):
        self.app.sm.current = "main_menu"
        svc = self._svc()
        svc._bound = True
        svc.bump()
        self.clock.schedule_once.assert_not_called()

    def test_fire_map_calls_go_home(self):
        svc = self._svc()
        svc._bound = True
        svc._fire()
        self.app.go_home.assert_called_once()
        self.app.go_back.assert_not_called()

    def test_fire_game_calls_go_back(self):
        self.app.sm.current = "explore"
        svc = self._svc()
        svc._bound = True
        # After go_back, pretend we landed on the map so re-bump schedules.
        def go_back():
            self.app.sm.current = "game_select"

        self.app.go_back.side_effect = go_back
        svc._fire()
        self.app.go_back.assert_called_once()
        self.app.go_home.assert_not_called()

    def test_pause_cancels_and_blocks_fire(self):
        svc = self._svc()
        svc._bound = True
        svc.bump()
        ev = self.scheduled[0][2]
        svc.pause()
        ev.cancel.assert_called()
        self.app.go_home.reset_mock()
        svc._fire()
        self.app.go_home.assert_not_called()

    def test_demo_active_skips_bump(self):
        self.app.demo.active = True
        svc = self._svc()
        svc._bound = True
        svc.bump()
        self.clock.schedule_once.assert_not_called()

    def test_paused_blocks_bump_even_if_demo_inactive(self):
        """Demo start() pauses idle; go_home→bump must not reschedule."""
        self.app.demo.active = False
        svc = self._svc()
        svc._bound = True
        svc.pause()
        svc.bump()
        self.clock.schedule_once.assert_not_called()
        self.app.go_home.reset_mock()
        svc._fire()
        self.app.go_home.assert_not_called()

    def test_resume_after_pause_schedules_again(self):
        svc = self._svc()
        svc._bound = True
        svc.pause()
        svc.resume()
        self.assertEqual(len(self.scheduled), 1)
        self.assertEqual(self.scheduled[0][1], DEFAULT_MENU_IDLE_SEC)

    def test_disabled_never_schedules(self):
        svc = IdleService(self.app, clock=self.clock, enabled=False)
        with patch("services.idle_service.Window") as window:
            svc.start()
        window.bind.assert_not_called()
        svc.bump()
        self.clock.schedule_once.assert_not_called()


if __name__ == "__main__":
    unittest.main()
