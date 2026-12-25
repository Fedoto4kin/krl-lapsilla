"""DragFeedService round building + audio UX contract."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.drag_feed_service import (  # noqa: E402
    DIRECTION_SUBJECT_ONTO_RELATED,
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


def _load_relation_bundle(relation_key: str):
    """Load animals + related entities for a relation from app assets."""
    import json

    data = APP_ROOT / "assets" / "data"
    animals = json.loads((data / "entities_animals.json").read_text(encoding="utf-8"))
    relations = json.loads((data / "relation.json").read_text(encoding="utf-8"))
    related_file = {
        "eats": "entities_food.json",
        "home": "entities_home.json",
        "baby": "entities_baby.json",
    }[relation_key]
    related = json.loads((data / related_file).read_text(encoding="utf-8"))
    return animals, related, relations


def _load_hides(relation_key: str):
    import json

    path = APP_ROOT / "assets" / "data" / "match_hide.json"
    return json.loads(path.read_text(encoding="utf-8")).get(relation_key) or []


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

    def test_home_theme_subject_onto_related_from_assets(self):
        """Home 3-к-3: 2 animals (pieces) + 3 homes (targets), mapping home→animal."""
        animals, homes, relations = _load_relation_bundle("home")
        hides = _load_hides("home")
        svc = DragFeedService(animals, homes, relations, "home", hides=hides)
        for _ in range(20):
            svc.reset()
            while True:
                rnd = svc.new_round(
                    targets_count=3,
                    draggables_count=2,
                    direction=DIRECTION_SUBJECT_ONTO_RELATED,
                )
                if rnd is None:
                    break
                self.assertEqual(len(rnd["targets"]), 3)
                self.assertEqual(len(rnd["foods"]), 2)
                self.assertEqual(len(rnd["mapping"]), 2)
                for home_id, animal in rnd["mapping"].items():
                    self.assertEqual(relations[animal]["home"], home_id)
                    self.assertIn(home_id, rnd["targets"])
                    self.assertIn(animal, rnd["foods"])
                distractors = set(rnd["targets"]) - set(rnd["mapping"])
                self.assertEqual(len(distractors), 1)
                for animal in rnd["foods"]:
                    own_home = relations[animal]["home"]
                    hidden = svc._hide_related.get(animal, set())
                    self.assertFalse(hidden & (set(rnd["targets"]) - {own_home}))

    def test_eats_bird_and_hen_never_share_a_round(self):
        """bird→bug and hen→earthworm cross-hide; 3-к-3 must not co-present them."""
        animals, foods, relations = _load_relation_bundle("eats")
        hides = _load_hides("eats")
        self.assertIn(["hen", "bug"], hides)
        self.assertIn(["bird", "earthworm"], hides)
        self.assertIn(["duck", "grain"], hides)
        self.assertIn(["squirrel", "grain"], hides)
        svc = DragFeedService(animals, foods, relations, "eats", hides=hides)
        self.assertTrue(svc._conflicts_with_picked("bird", ["hen"]))
        self.assertTrue(svc._conflicts_with_picked("hen", ["bird"]))
        self.assertTrue(svc._conflicts_with_picked("squirrel", ["mouse"]))
        self.assertTrue(svc._conflicts_with_picked("duck", ["mouse"]))
        for _ in range(80):
            svc.reset()
            while True:
                rnd = svc.new_round(2, 3)
                if rnd is None:
                    break
                targets = set(rnd["targets"])
                self.assertFalse({"bird", "hen"} <= targets, rnd["targets"])
                on_screen = set(rnd["foods"])
                self.assertFalse(
                    {"bug", "earthworm"} <= on_screen,
                    (rnd["targets"], rnd["foods"]),
                )
                for animal in rnd["targets"]:
                    hidden = svc._hide_related.get(animal, set())
                    self.assertFalse(hidden & (on_screen - {rnd["mapping"][animal]}))

    def test_baby_theme_round_with_small_pool(self):
        """Baby has 5 pairs — still enough for 2+3 with one distractor."""
        animals, babies, relations = _load_relation_bundle("baby")
        svc = DragFeedService(animals, babies, relations, "baby")
        self.assertGreaterEqual(len(svc.sequence), 2)
        rnd = svc.new_round(2, 3)
        self.assertIsNotNone(rnd)
        self.assertEqual(len(rnd["foods"]), 3)
        correct = set(rnd["mapping"].values())
        self.assertEqual(len(correct), 2)
        self.assertEqual(len([x for x in rnd["foods"] if x not in correct]), 1)

    def test_stops_after_total_rounds(self):
        svc = DragFeedService(SUBJECTS, RELATED, RELATIONS, "eats")
        # 4 animals → total_rounds = 2
        self.assertEqual(svc._total_rounds, 2)
        self.assertIsNotNone(svc.new_round(2, 3))
        self.assertIsNotNone(svc.new_round(2, 3))
        self.assertIsNone(svc.new_round(2, 3))

    def test_hide_blocks_cross_ambiguous_targets(self):
        """Duck+pike must not share a round: each hide is the other's home."""
        subjects = {
            "duck": {"krl": "šorža"},
            "pike": {"krl": "haugi"},
            "bear": {"krl": "kondie"},
        }
        related = {
            "lake": {"krl": "järvi"},
            "river": {"krl": "jogi"},
            "den": {"krl": "merluuga"},
            "forest": {"krl": "meččä"},
        }
        relations = {
            "duck": {"home": "lake"},
            "pike": {"home": "river"},
            "bear": {"home": "den"},
        }
        hides = [["duck", "river"], ["pike", "lake"]]
        svc = DragFeedService(
            subjects, related, relations, "home", hides=hides
        )
        for _ in range(30):
            svc.reset()
            while True:
                rnd = svc.new_round(2, 3)
                if rnd is None:
                    break
                self.assertFalse(
                    {"duck", "pike"}.issubset(rnd["targets"]),
                    rnd["targets"],
                )
                for animal in rnd["targets"]:
                    hidden = svc._hide_related.get(animal, set())
                    others = {
                        rnd["mapping"][o]
                        for o in rnd["targets"]
                        if o != animal
                    }
                    self.assertFalse(hidden & others)

    def test_only_cross_hidden_pair_cannot_form_round(self):
        subjects = {
            "duck": {"krl": "šorža"},
            "pike": {"krl": "haugi"},
        }
        related = {
            "lake": {"krl": "järvi"},
            "river": {"krl": "jogi"},
            "forest": {"krl": "meččä"},
        }
        relations = {
            "duck": {"home": "lake"},
            "pike": {"home": "river"},
        }
        hides = [["duck", "river"], ["pike", "lake"]]
        svc = DragFeedService(
            subjects, related, relations, "home", hides=hides
        )
        self.assertIsNone(svc.new_round(2, 3))

    def test_distractor_not_from_target_hides(self):
        subjects = {
            "duck": {"krl": "šorža"},
            "bear": {"krl": "kondie"},
        }
        related = {
            "lake": {"krl": "järvi"},
            "den": {"krl": "merluuga"},
            "river": {"krl": "jogi"},
            "forest": {"krl": "meččä"},
        }
        relations = {
            "duck": {"home": "lake"},
            "bear": {"home": "den"},
        }
        hides = [["duck", "river"]]
        svc = DragFeedService(
            subjects, related, relations, "home", hides=hides
        )
        rnd = svc.new_round(2, 3)
        self.assertIsNotNone(rnd)
        self.assertNotIn("river", rnd["foods"])

    def test_subject_onto_related_distractor_respects_hides(self):
        subjects = {
            "duck": {"krl": "šorža"},
            "bear": {"krl": "kondie"},
        }
        related = {
            "lake": {"krl": "järvi"},
            "den": {"krl": "merluuga"},
            "river": {"krl": "jogi"},
            "forest": {"krl": "meččä"},
        }
        relations = {
            "duck": {"home": "lake"},
            "bear": {"home": "den"},
        }
        hides = [["duck", "river"]]
        svc = DragFeedService(
            subjects, related, relations, "home", hides=hides
        )
        rnd = svc.new_round(
            targets_count=3,
            draggables_count=2,
            direction=DIRECTION_SUBJECT_ONTO_RELATED,
        )
        self.assertIsNotNone(rnd)
        self.assertEqual(set(rnd["foods"]), {"duck", "bear"})
        self.assertNotIn("river", rnd["targets"])
        self.assertEqual(rnd["mapping"]["lake"], "duck")
        self.assertEqual(rnd["mapping"]["den"], "bear")


if __name__ == "__main__":
    unittest.main()
