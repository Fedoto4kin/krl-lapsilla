"""Pair-review finale: batches, three modes, pair-voice contract."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.pair_review_service import (  # noqa: E402
    MODE_ASSEMBLE,
    MODE_MEMORY,
    MODE_SETTLE,
    SETTLE_PROMPT_REPEAT_SEC,
    SUCCESS_PHRASES,
    PairReviewService,
    assemble_prompt_audio_steps,
    correct_join_audio_steps,
    join_is_correct,
    memory_deck,
    memory_faces_match,
    memory_first_open_audio_steps,
    memory_second_flip_audio,
    page_done_audio_steps,
    settle_prompt_audio_steps,
    validate_finish_config,
    wrong_join_audio_steps,
)


SUBJECTS = {
    "cat": {"krl": "kazi"},
    "dog": {"krl": "koira"},
    "cow": {"krl": "lehmä"},
    "mouse": {"krl": "hiiri"},
    "horse": {"krl": "hebo"},
}
RELATED = {
    "milk": {},
    "bone": {},
    "hay": {},
    "grain": {},
    "grass": {},
}
RELATIONS = {
    "cat": {"eats": "milk"},
    "dog": {"eats": "bone"},
    "cow": {"eats": "hay"},
    "mouse": {"eats": "grain"},
    "horse": {"eats": "grass"},
}


def _drain(svc, batch_size=3):
    rounds = []
    while True:
        rnd = svc.new_round(batch_size)
        if rnd is None:
            break
        rounds.append(rnd)
    return rounds


def _load_relation_bundle(relation_key: str):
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
    data = APP_ROOT / "assets" / "data"
    return json.loads((data / "match_hide.json").read_text(encoding="utf-8")).get(
        relation_key
    ) or []


class TestPairVoiceContract(unittest.TestCase):
    def test_correct_join_is_animal_then_related_without_praise(self):
        steps = correct_join_audio_steps("cat", "milk")
        self.assertEqual(steps, (("subject", "cat"), ("related", "milk")))
        self.assertNotIn("praise", [kind for kind, _ in steps])

    def test_wrong_join_does_not_voice_either_word(self):
        steps = wrong_join_audio_steps()
        self.assertEqual(steps, (("wrong_phrase", None),))
        spoken = [eid for _kind, eid in steps if eid]
        self.assertNotIn("cat", spoken)
        self.assertNotIn("milk", spoken)
        self.assertNotIn("molocca", [eid for _kind, eid in steps])

    def test_finished_page_is_the_match_confirmation(self):
        steps = page_done_audio_steps()
        self.assertEqual(steps, (("praise", None),))
        self.assertEqual(
            SUCCESS_PHRASES,
            ("hyvin", "ka", "da", "verno", "oigie", "toži", "molocca"),
        )

    def test_three_modes_prompt_differently(self):
        """Food is silent until a join; home calls; baby speaks the opened card."""
        self.assertEqual(assemble_prompt_audio_steps(), ())
        self.assertEqual(
            settle_prompt_audio_steps("house"),
            (("related", "house"),),
        )
        self.assertEqual(SETTLE_PROMPT_REPEAT_SEC, 3.0)
        baby_first = {"animal": "cow", "side": "related", "entity_id": "calf"}
        self.assertEqual(
            memory_first_open_audio_steps(baby_first),
            (("related", "calf"),),
        )

    def test_memory_match_follows_click_order(self):
        mapping = {"cow": "calf"}
        deck = memory_deck(["cow"], mapping)
        self.assertEqual(
            {(card["side"], card["entity_id"]) for card in deck},
            {("subject", "cow"), ("related", "calf")},
        )
        baby = {"animal": "cow", "side": "related", "entity_id": "calf"}
        adult = {"animal": "cow", "side": "subject", "entity_id": "cow"}
        self.assertTrue(memory_faces_match(baby, adult))
        # Opened baby first, then adult → adult, then baby again.
        self.assertEqual(
            memory_second_flip_audio(baby, adult, mapping),
            (("subject", "cow"), ("related", "calf")),
        )
        # Opened adult first, then baby → baby, then adult again.
        self.assertEqual(
            memory_second_flip_audio(adult, baby, mapping),
            (("related", "calf"), ("subject", "cow")),
        )

    def test_memory_mismatch_is_not_a_pair(self):
        mapping = {"cow": "calf", "horse": "foal"}
        adult = {"animal": "cow", "side": "subject", "entity_id": "cow"}
        foal = {"animal": "horse", "side": "related", "entity_id": "foal"}
        self.assertFalse(memory_faces_match(adult, foal))
        steps = memory_second_flip_audio(adult, foal, mapping)
        self.assertEqual(steps, wrong_join_audio_steps())
        spoken = [eid for _kind, eid in steps if eid]
        self.assertEqual(spoken, [])

    def test_join_check(self):
        mapping = {"cat": "milk"}
        self.assertTrue(join_is_correct(mapping, "cat", "milk"))
        self.assertFalse(join_is_correct(mapping, "cat", "bone"))


class TestPairReviewRounds(unittest.TestCase):
    def test_short_tail_is_cut_off(self):
        svc = PairReviewService(SUBJECTS, RELATED, RELATIONS, "eats")
        rounds = _drain(svc, 3)
        sizes = [len(rnd["animals"]) for rnd in rounds]
        # 5 pairs → one full page of 3; leftover 2 are dropped.
        self.assertEqual(sizes, [3])
        seen = [animal for rnd in rounds for animal in rnd["animals"]]
        self.assertEqual(len(seen), 3)
        self.assertTrue(set(seen) <= set(svc.sequence))
        self.assertIsNone(svc.new_round(3))

    def test_ten_pairs_keep_full_pages_only(self):
        subjects = {f"a{i}": {} for i in range(10)}
        related = {f"r{i}": {} for i in range(10)}
        relations = {f"a{i}": {"eats": f"r{i}"} for i in range(10)}
        svc = PairReviewService(subjects, related, relations, "eats")
        sizes = [len(rnd["animals"]) for rnd in _drain(svc, 3)]
        # 3+3+3+1 → drop the single leftover.
        self.assertEqual(sizes, [3, 3, 3])

    def test_round_has_no_distractors(self):
        svc = PairReviewService(SUBJECTS, RELATED, RELATIONS, "eats")
        rnd = svc.new_round(3)
        self.assertEqual(set(rnd["options"]), set(rnd["mapping"].values()))
        self.assertEqual(len(rnd["options"]), len(rnd["animals"]))
        self.assertEqual(len(set(rnd["mapping"].values())), len(rnd["animals"]))

    def test_dealt_pairs_are_canonical_and_unique(self):
        svc = PairReviewService(SUBJECTS, RELATED, RELATIONS, "eats")
        seen = []
        for rnd in _drain(svc, 3):
            self.assertEqual(len(rnd["animals"]), 3)
            for animal in rnd["animals"]:
                self.assertEqual(rnd["mapping"][animal], RELATIONS[animal]["eats"])
                seen.append(animal)
        self.assertEqual(len(seen), len(set(seen)))
        self.assertTrue(set(seen) <= set(svc.sequence))

    def test_shared_related_is_not_on_one_page(self):
        relations = {
            "cat": {"eats": "milk"},
            "kit": {"eats": "milk"},
            "cow": {"eats": "hay"},
            "dog": {"eats": "bone"},
            "horse": {"eats": "grass"},
        }
        subjects = {key: {} for key in relations}
        related = {"milk": {}, "hay": {}, "bone": {}, "grass": {}}
        svc = PairReviewService(subjects, related, relations, "eats", batch_size=3)
        # pop() takes the end: kit first, then cat (same food — held back).
        svc._deck = ["horse", "dog", "cow", "cat", "kit"]
        rounds = _drain(svc)
        for rnd in rounds:
            self.assertEqual(len(rnd["animals"]), 3)
            self.assertFalse({"cat", "kit"} <= set(rnd["animals"]))
        seen = [animal for rnd in rounds for animal in rnd["animals"]]
        self.assertEqual(len(seen), 3)
        self.assertTrue(set(seen) <= set(subjects))

    def test_food_finish_keeps_hen_off_grain_pages(self):
        """Hen also fits grain; mouse's grain must not share her assemble page."""
        animals, foods, relations = _load_relation_bundle("eats")
        hides = _load_hides("eats")
        self.assertIn(["hen", "grain"], hides)
        svc = PairReviewService(
            animals, foods, relations, "eats", batch_size=3, hides=hides
        )
        self.assertTrue(svc._conflicts_with_picked("hen", ["mouse"]))
        self.assertTrue(svc._conflicts_with_picked("mouse", ["hen"]))
        for _ in range(80):
            svc.reset()
            rounds = _drain(svc, 3)
            self.assertGreaterEqual(len(rounds), 1)
            for rnd in rounds:
                self.assertEqual(len(rnd["animals"]), 3)
                animals_on_page = set(rnd["animals"])
                foods_on_page = set(rnd["options"])
                self.assertFalse({"cow", "hen", "mouse"} <= animals_on_page, rnd)
                self.assertFalse(
                    "hen" in animals_on_page and "grain" in foods_on_page,
                    rnd,
                )
                for animal in rnd["animals"]:
                    hidden = svc._hide_related.get(animal, set())
                    others = foods_on_page - {rnd["mapping"][animal]}
                    self.assertFalse(hidden & others, rnd)

    def test_home_finish_keeps_pike_off_duck_pages(self):
        animals, homes, relations = _load_relation_bundle("home")
        hides = _load_hides("home")
        svc = PairReviewService(
            animals, homes, relations, "home", batch_size=3, hides=hides
        )
        self.assertTrue(svc._conflicts_with_picked("pike", ["duck"]))
        self.assertTrue(svc._conflicts_with_picked("duck", ["pike"]))
        for _ in range(80):
            svc.reset()
            rounds = _drain(svc, 3)
            self.assertGreaterEqual(len(rounds), 1)
            for rnd in rounds:
                self.assertEqual(len(rnd["animals"]), 3)
                self.assertFalse({"pike", "duck"} <= set(rnd["animals"]), rnd)
                homes_on_page = set(rnd["options"])
                for animal in rnd["animals"]:
                    hidden = svc._hide_related.get(animal, set())
                    others = homes_on_page - {rnd["mapping"][animal]}
                    self.assertFalse(hidden & others, rnd)

    def test_filter_voiced_drops_a_silent_side(self):
        svc = PairReviewService(SUBJECTS, RELATED, RELATIONS, "eats")
        svc.filter_voiced(
            has_subject=lambda eid: eid != "cat",
            has_related=lambda eid: eid != "bone",
        )
        self.assertNotIn("cat", svc.sequence)
        self.assertNotIn("dog", svc.sequence)
        self.assertIn("cow", svc.sequence)

    def test_empty_deck_does_not_count_as_finished_work(self):
        svc = PairReviewService({}, {}, {}, "eats")
        self.assertIsNone(svc.new_round(3))
        self.assertEqual(svc.rounds_done, 0)

    def test_home_and_baby_deal_full_pages_only(self):
        for key in ("home", "baby"):
            animals, related, relations = _load_relation_bundle(key)
            svc = PairReviewService(animals, related, relations, key)
            self.assertGreaterEqual(len(svc.sequence), 1)
            rounds = _drain(svc, 3)
            for rnd in rounds:
                self.assertEqual(len(rnd["animals"]), 3)
            seen = [animal for rnd in rounds for animal in rnd["animals"]]
            self.assertEqual(len(seen), len(set(seen)))
            self.assertTrue(set(seen) <= set(svc.sequence))
            expected_pages = len(svc.sequence) // 3
            self.assertEqual(len(rounds), expected_pages)


class TestFinishConfigs(unittest.TestCase):
    def test_each_section_has_its_own_mode(self):
        modes = {}
        for name in ("food_finish", "home_finish", "baby_finish"):
            path = APP_ROOT / "configs" / "games" / f"{name}.json"
            cfg = json.loads(path.read_text(encoding="utf-8"))
            modes[cfg["relation_key"]] = cfg["mode"]
            subject = {"eats": "animal", "home": "animal", "baby": "animal"}[
                cfg["relation_key"]
            ]
            related = {"eats": "food", "home": "home", "baby": "baby"}[
                cfg["relation_key"]
            ]
            self.assertEqual(
                validate_finish_config(cfg, subject, related),
                cfg["mode"],
            )
        self.assertEqual(
            modes,
            {"eats": MODE_ASSEMBLE, "home": MODE_SETTLE, "baby": MODE_MEMORY},
        )

    def test_reversed_direction_is_rejected(self):
        cfg = {
            "mode": MODE_ASSEMBLE,
            "entity_type": "food",
            "option_type": "animal",
            "batch_size": 3,
        }
        with self.assertRaises(ValueError):
            validate_finish_config(cfg, "animal", "food")

    def test_finish_nodes_are_enabled(self):
        expected = {
            "food_games_map.json": "games/food_finish.json",
            "home_games_map.json": "games/home_finish.json",
            "baby_games_map.json": "games/baby_finish.json",
        }
        for filename, config in expected.items():
            menu = json.loads(
                (APP_ROOT / "configs" / "menus" / filename).read_text(encoding="utf-8")
            )
            finish = next(btn for btn in menu["buttons"] if btn["id"] == "finish")
            self.assertTrue(finish["enabled"])
            self.assertEqual(finish["action"], "pair_review")
            self.assertEqual(finish["config"], config)


if __name__ == "__main__":
    unittest.main()
