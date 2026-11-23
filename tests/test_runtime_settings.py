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
    def test_idle_defaults_off_for_app(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("KRL_IDLE", None)
            os.environ.pop("KRL_IDLE_MENU_SEC", None)
            os.environ.pop("KRL_IDLE_GAME_SEC", None)
            rs = _reload()
        self.assertFalse(rs.KRL_IDLE)
        self.assertEqual(rs.KRL_IDLE_MENU_SEC, rs.DEFAULT_IDLE_MENU_SEC)
        self.assertEqual(rs.KRL_IDLE_GAME_SEC, rs.DEFAULT_IDLE_GAME_SEC)

    def test_idle_enabled_and_custom_seconds(self):
        env = {
            "KRL_IDLE": "1",
            "KRL_IDLE_MENU_SEC": "90",
            "KRL_IDLE_GAME_SEC": "240",
        }
        with patch.dict(os.environ, env, clear=False):
            rs = _reload()
        self.assertTrue(rs.KRL_IDLE)
        self.assertEqual(rs.KRL_IDLE_MENU_SEC, 90.0)
        self.assertEqual(rs.KRL_IDLE_GAME_SEC, 240.0)

    def test_idle_false_aliases(self):
        for raw in ("0", "false", "off", "no"):
            with patch.dict(os.environ, {"KRL_IDLE": raw}, clear=False):
                rs = _reload()
            self.assertFalse(rs.KRL_IDLE, msg=raw)


if __name__ == "__main__":
    unittest.main()
