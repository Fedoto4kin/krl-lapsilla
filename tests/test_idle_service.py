"""IdleService: screensaver policy and timer fire without full UI loop."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.idle_service import (  # noqa: E402
    ACTION_HOME,
    DEFAULT_TIMEOUT_SEC,
    IdleService,
    idle_action,
    idle_timeout,
)


class IdlePolicyTests(unittest.TestCase):
    def test_screensaver_does_nothing(self):
        self.assertIsNone(idle_action("intro"))
        self.assertIsNone(idle_action(None))
        self.assertIsNone(idle_timeout("intro"))

    def test_menu_map_and_games_go_home(self):
        for name in (
            "main_menu",
            "game_select",
            "stub_home",
            "match_game",
            "explore",
            "drag_feed",
            "pair_review",
        ):
            self.assertEqual(idle_action(name), ACTION_HOME)
            self.assertEqual(idle_timeout(name), DEFAULT_TIMEOUT_SEC)

    def test_custom_timeout(self):
        self.assertEqual(idle_timeout("explore", timeout_sec=30), 30)
        self.assertEqual(DEFAULT_TIMEOUT_SEC, 15 * 60)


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
        kwargs.setdefault("kiosk", True)
        return IdleService(
            self.app, clock=self.clock, enabled=True, **kwargs
        )

    def test_bump_schedules_fifteen_minutes(self):
        svc = self._svc()
        with patch("services.idle_service.Window"):
            svc._bound = True
            svc.bump()
        self.assertEqual(len(self.scheduled), 1)
        self.assertEqual(self.scheduled[0][1], DEFAULT_TIMEOUT_SEC)

    def test_bump_same_timeout_in_a_game(self):
        self.app.sm.current = "match_game"
        svc = self._svc()
        with patch("services.idle_service.Window"):
            svc._bound = True
            svc.bump()
        self.assertEqual(self.scheduled[0][1], DEFAULT_TIMEOUT_SEC)

    def test_bump_schedules_on_main_menu(self):
        self.app.sm.current = "main_menu"
        svc = self._svc()
        with patch("services.idle_service.Window"):
            svc._bound = True
            svc.bump()
        self.assertEqual(self.scheduled[0][1], DEFAULT_TIMEOUT_SEC)

    def test_bump_skips_on_intro(self):
        self.app.sm.current = "intro"
        svc = self._svc()
        svc._bound = True
        svc.bump()
        self.clock.schedule_once.assert_not_called()

    def test_fire_resets_progress_and_goes_home(self):
        svc = self._svc()
        svc._bound = True
        svc._fire()
        self.app.reset_progress.assert_called_once()
        self.app.go_home.assert_called_once()
        self.app.go_back.assert_not_called()
        self.app.demo.start.assert_not_called()

    def test_fire_from_a_game_does_not_step_back(self):
        self.app.sm.current = "explore"
        svc = self._svc()
        svc._bound = True
        svc._fire()
        self.app.reset_progress.assert_called_once()
        self.app.go_home.assert_called_once()
        self.app.go_back.assert_not_called()

    def test_pause_cancels_and_blocks_fire(self):
        svc = self._svc()
        svc._bound = True
        svc.bump()
        ev = self.scheduled[0][2]
        svc.pause()
        ev.cancel.assert_called()
        self.app.go_home.reset_mock()
        self.app.reset_progress.reset_mock()
        svc._fire()
        self.app.go_home.assert_not_called()
        self.app.reset_progress.assert_not_called()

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
        self.assertEqual(self.scheduled[0][1], DEFAULT_TIMEOUT_SEC)

    def test_non_kiosk_never_resets_or_schedules(self):
        svc = IdleService(
            self.app, clock=self.clock, enabled=True, kiosk=False
        )
        with patch("services.idle_service.Window") as window:
            svc.start()
        window.bind.assert_not_called()
        svc.bump()
        svc._fire()
        self.clock.schedule_once.assert_not_called()
        self.app.reset_progress.assert_not_called()
        self.app.go_home.assert_not_called()

    def test_disabled_never_schedules(self):
        svc = IdleService(
            self.app, clock=self.clock, enabled=False, kiosk=True
        )
        with patch("services.idle_service.Window") as window:
            svc.start()
        window.bind.assert_not_called()
        svc.bump()
        self.clock.schedule_once.assert_not_called()


if __name__ == "__main__":
    unittest.main()
