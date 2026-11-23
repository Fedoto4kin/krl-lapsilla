"""Map action lookup stays a table, not a chain of screen names."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screens.menu.game_actions import (  # noqa: E402
    loads_game_config,
    screen_name_for_action,
)


class GameActionTests(unittest.TestCase):
    def test_known_actions_open_the_shared_engines(self):
        self.assertEqual(screen_name_for_action("match"), "match_game")
        self.assertEqual(screen_name_for_action("game"), "match_game")
        self.assertEqual(screen_name_for_action("drag_feed"), "drag_feed")
        self.assertEqual(screen_name_for_action("pair_review"), "pair_review")
        self.assertEqual(screen_name_for_action("explore"), "explore")

    def test_explore_keeps_the_menu_button_other_actions_load_json(self):
        self.assertFalse(loads_game_config("explore"))
        self.assertTrue(loads_game_config("match"))
        self.assertTrue(loads_game_config("drag_feed"))
        self.assertTrue(loads_game_config("pair_review"))

    def test_stub_and_unknown_are_not_in_the_table(self):
        self.assertIsNone(screen_name_for_action("stub"))
        self.assertIsNone(screen_name_for_action("nope"))
        self.assertFalse(loads_game_config("stub"))


if __name__ == "__main__":
    unittest.main()
