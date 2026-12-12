"""Per-theme completion. Themes do not lock each other."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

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


if __name__ == "__main__":
    unittest.main()
