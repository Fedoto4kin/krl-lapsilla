"""Per-theme completion. Journey locks the next theme; overview does not."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = REPO_ROOT / "app"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from core.play_mode import (  # noqa: E402
    MODE_JOURNEY,
    MODE_OVERVIEW,
    theme_open,
)
from core.profile import AppProfile, KioskProfile  # noqa: E402
from services.progress_service import STATUS_DONE  # noqa: E402
from services.theme_trail import theme_done, theme_rows  # noqa: E402


class _Progress:
    def __init__(self, done):
        self._done = set(done)

    def status(self, map_id, node_id):
        if (map_id, node_id) in self._done:
            return STATUS_DONE
        return "not_started"


_MAPS = {
    "menus/food.json": {
        "id": "food",
        "buttons": [
            {"id": "explore", "enabled": True},
            {"id": "match", "enabled": True},
        ],
    },
    "menus/home.json": {
        "id": "home",
        "buttons": [{"id": "explore", "enabled": True}],
    },
}
_ITEMS = [
    {"action": "menu", "config": "menus/food.json"},
    {"action": "menu", "config": "menus/home.json"},
    {"action": "stub", "target": "stub"},
]


class ThemeTrailTests(unittest.TestCase):
    def setUp(self):
        self.rows = theme_rows(_ITEMS, _MAPS.get)

    def test_rows_skip_stubs(self):
        self.assertEqual([row["map_id"] for row in self.rows], ["food", "home"])

    def test_themes_complete_independently(self):
        progress = _Progress([("home", "explore")])
        self.assertFalse(theme_done(progress, "food", ["explore", "match"]))
        self.assertTrue(theme_done(progress, "home", ["explore"]))

    def test_partial_theme_is_not_done(self):
        progress = _Progress([("food", "explore")])
        self.assertFalse(theme_done(progress, "food", ["explore", "match"]))

    def test_journey_locks_home_until_food_is_done(self):
        progress = _Progress([])
        web = AppProfile()
        self.assertTrue(
            theme_open(progress, MODE_JOURNEY, "food", self.rows, web)
        )
        self.assertFalse(
            theme_open(progress, MODE_JOURNEY, "home", self.rows, web)
        )
        done = _Progress([("food", "explore"), ("food", "match")])
        self.assertTrue(theme_open(done, MODE_JOURNEY, "home", self.rows, web))

    def test_overview_and_kiosk_leave_themes_open(self):
        progress = _Progress([])
        web = AppProfile()
        kiosk = KioskProfile()
        self.assertTrue(
            theme_open(progress, MODE_OVERVIEW, "home", self.rows, web)
        )
        self.assertTrue(
            theme_open(progress, MODE_JOURNEY, "home", self.rows, kiosk)
        )


if __name__ == "__main__":
    unittest.main()
