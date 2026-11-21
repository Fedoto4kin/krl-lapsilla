"""DragFeedService round building + audio UX contract."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.drag_feed_service import (  # noqa: E402
    VOICE_CORRECT_OPTION_WORD,
    DragFeedService,
    correct_drop_audio_steps,
)


SUBJECTS = {
    "cat": {"krl": "kazi"},
    "dog": {"krl": "koira"},
    "cow": {"krl": "lehmä"},
    "mouse": {"krl": "hiiri"},
}
RELATED = {
    "milk": {"krl": "maido"},
    "bone": {"krl": "luu"},
    "hay": {"krl": "heinä"},
    "grain": {"krl": "jyvä"},
    "cheese": {"krl": "juusto"},
}
RELATIONS = {
    "cat": {"eats": "milk"},
    "dog": {"eats": "bone"},
    "cow": {"eats": "hay"},
    "mouse": {"eats": "grain"},
}


class TestCorrectDropAudio(unittest.TestCase):
    def test_drag_feed_does_not_voice_option_word(self):
        """Unlike match: praise only after correct park."""
        self.assertFalse(VOICE_CORRECT_OPTION_WORD)
        self.assertEqual(correct_drop_audio_steps(), ("praise",))
        self.assertEqual(
            correct_drop_audio_steps(voice_option_word=True),
            ("praise", "option_word"),
        )


class TestDragFeedRound(unittest.TestCase):
    def test_round_has_targets_foods_and_mapping(self):
        svc = DragFeedService(SUBJECTS, RELATED, RELATIONS, "eats")
        rnd = svc.new_round(targets_count=2, draggables_count=3)
        self.assertIsNotNone(rnd)
        self.assertEqual(len(rnd["targets"]), 2)
        self.assertEqual(len(rnd["foods"]), 3)
        self.assertEqual(len(rnd["mapping"]), 2)
        for animal, food in rnd["mapping"].items():
            self.assertIn(animal, rnd["targets"])
            self.assertIn(food, rnd["foods"])
            self.assertEqual(RELATIONS[animal]["eats"], food)
        # one distractor
        correct = set(rnd["mapping"].values())
        distractors = [f for f in rnd["foods"] if f not in correct]
        self.assertEqual(len(distractors), 1)


if __name__ == "__main__":
    unittest.main()
