"""runtime_settings: env flags for idle (kiosk) vs app default."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))


def _reload():
    import runtime_settings as rs

    return importlib.reload(rs)


class RuntimeSettingsTests(unittest.TestCase):
    def _clear_kiosk_env(self):
        for key in (
            "KRL_IDLE",
            "KRL_IDLE_MENU_SEC",
            "KRL_IDLE_GAME_SEC",
            "KRL_KIOSK",
            "KRL_FULLSCREEN",
            "KRL_HIDE_CURSOR",
            "KRL_FULLSCREEN_EXCLUSIVE",
        ):
            os.environ.pop(key, None)

    def test_idle_defaults_off_for_app(self):
        with patch.dict(os.environ, {}, clear=False):
            self._clear_kiosk_env()
            rs = _reload()
        self.assertFalse(rs.KRL_IDLE)
        self.assertFalse(rs.KRL_KIOSK)
        self.assertFalse(rs.KRL_FULLSCREEN)
        self.assertFalse(rs.KRL_HIDE_CURSOR)
        self.assertFalse(rs.KRL_FULLSCREEN_EXCLUSIVE)
        self.assertEqual(rs.map_margin_left(), 0.0)
        self.assertEqual(rs.KRL_IDLE_MENU_SEC, rs.DEFAULT_IDLE_MENU_SEC)
        self.assertEqual(rs.KRL_IDLE_GAME_SEC, rs.DEFAULT_IDLE_GAME_SEC)

    def test_idle_enabled_and_custom_seconds(self):
        env = {
            "KRL_IDLE": "1",
            "KRL_IDLE_MENU_SEC": "90",
            "KRL_IDLE_GAME_SEC": "240",
        }
        with patch.dict(os.environ, env, clear=False):
            os.environ.pop("KRL_KIOSK", None)
            rs = _reload()
        self.assertTrue(rs.KRL_IDLE)
        self.assertEqual(rs.KRL_IDLE_MENU_SEC, 90.0)
        self.assertEqual(rs.KRL_IDLE_GAME_SEC, 240.0)

    def test_idle_false_aliases(self):
        for raw in ("0", "false", "off", "no"):
            with patch.dict(os.environ, {"KRL_IDLE": raw}, clear=False):
                os.environ.pop("KRL_KIOSK", None)
                rs = _reload()
            self.assertFalse(rs.KRL_IDLE, msg=raw)

    def test_kiosk_implies_idle_fullscreen_hide_cursor(self):
        with patch.dict(os.environ, {"KRL_KIOSK": "1"}, clear=False):
            os.environ.pop("KRL_IDLE", None)
            os.environ.pop("KRL_FULLSCREEN", None)
            os.environ.pop("KRL_HIDE_CURSOR", None)
            os.environ.pop("KRL_FULLSCREEN_EXCLUSIVE", None)
            rs = _reload()
        self.assertTrue(rs.KRL_KIOSK)
        self.assertTrue(rs.KRL_IDLE)
        self.assertTrue(rs.KRL_FULLSCREEN)
        self.assertTrue(rs.KRL_HIDE_CURSOR)
        self.assertFalse(rs.KRL_FULLSCREEN_EXCLUSIVE)
        # Map nodes clear the sibling shell EdgeTab under KRL_KIOSK.
        self.assertEqual(rs.KIOSK_SHELL_TAB_PX, 42)
        self.assertEqual(rs.map_margin_left(), 42.0)

    def test_explicit_idle_off_wins_over_kiosk(self):
        with patch.dict(
            os.environ, {"KRL_KIOSK": "1", "KRL_IDLE": "0"}, clear=False
        ):
            rs = _reload()
        self.assertTrue(rs.KRL_KIOSK)
        self.assertFalse(rs.KRL_IDLE)


if __name__ == "__main__":
    unittest.main()
