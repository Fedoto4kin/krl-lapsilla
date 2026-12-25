"""Two browsers keep two progress files."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from core.paths import load_data  # noqa: E402
from server.drag_play import _RUNS as DRAG_RUNS  # noqa: E402
from server.finish_play import _RUNS as FINISH_RUNS  # noqa: E402
from server.main import app, clear_all_runs  # noqa: E402
from server.sessions import COOKIE  # noqa: E402


class SessionServerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._build = os.environ.get("KRL_BUILD")
        os.environ["KRL_SESSION_DIR"] = self._tmp.name
        os.environ["KRL_COOKIE_SECURE"] = "0"
        os.environ["KRL_BUILD"] = "web"
        clear_all_runs()
        self.left = TestClient(app)
        self.right = TestClient(app)
        self.relations = load_data("relation.json")

    def tearDown(self):
        clear_all_runs()
        self._tmp.cleanup()
        os.environ.pop("KRL_SESSION_DIR", None)
        os.environ.pop("KRL_COOKIE_SECURE", None)
        if self._build is None:
            os.environ.pop("KRL_BUILD", None)
        else:
            os.environ["KRL_BUILD"] = self._build

    def _assert_no_correct(self, payload):
        if isinstance(payload, dict):
            self.assertNotIn("correct", payload)
            self.assertNotIn("mapping", payload)
            for value in payload.values():
                self._assert_no_correct(value)
        elif isinstance(payload, list):
            for item in payload:
                self._assert_no_correct(item)

    def _sid(self, client):
        return client.cookies.get(COOKIE)

    def test_health(self):
        self.assertEqual(self.left.get("/").json(), {"ok": True})

    def test_two_cookies_do_not_share_progress(self):
        document = {"maps": {"food": {"explore": "done"}}}
        saved = self.left.put("/api/progress", json=document)
        self.assertEqual(saved.status_code, 200)
        cookie = saved.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=lax", cookie)
        self.assertEqual(self.left.get("/api/progress").json(), document)
        self.assertEqual(self.right.get("/api/progress").json(), {"maps": {}})

    def test_reset_clears_only_that_cookie(self):
        self.left.put("/api/progress", json={"maps": {"food": {"explore": "done"}}})
        self.right.put(
            "/api/progress",
            json={"maps": {"home": {"explore": "in_progress"}}},
        )
        cleared = self.left.post("/api/progress/reset")
        self.assertEqual(cleared.json(), {"maps": {}})
        self.assertEqual(self.left.get("/api/progress").json(), {"maps": {}})
        other = self.right.get("/api/progress").json()
        self.assertEqual(other["maps"]["home"]["explore"], "in_progress")

    def test_unknown_status_is_rejected(self):
        response = self.left.put(
            "/api/progress",
            json={"maps": {"food": {"explore": "finished"}}},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.left.get("/api/progress").json(), {"maps": {}})

    def test_menu_and_map_keep_the_first_node_open(self):
        menu = self.left.get("/api/menu")
        self.assertEqual(menu.status_code, 200)
        themes = menu.json()["themes"]
        self.assertEqual([theme["map_id"] for theme in themes], ["food", "home", "baby"])
        self.assertFalse(any(theme["done"] for theme in themes))
        self.assertEqual(themes[0]["done_count"], 0)
        self.assertEqual(themes[0]["node_count"], 5)
        self.assertFalse(themes[0]["locked"])
        self.assertTrue(themes[1]["locked"])
        self.assertTrue(themes[2]["locked"])
        closed = self.left.get("/api/maps/home")
        self.assertEqual(closed.status_code, 403)
        food = self.left.get("/api/maps/food")
        self.assertEqual(food.status_code, 200)
        nodes = food.json()["nodes"]
        self.assertTrue(nodes[0]["playable"])
        self.assertTrue(nodes[0]["invite"])
        self.assertTrue(nodes[0]["launch"])
        self.assertEqual(nodes[0]["action"], "explore")
        match = next(node for node in nodes if node["id"] == "match")
        self.assertFalse(match["playable"])
        self.assertFalse(match["launch"])
        missing = self.left.get("/api/maps/nope")
        self.assertEqual(missing.status_code, 404)
        mark = self.left.get("/assets/images/ui/yes.svg")
        self.assertEqual(mark.status_code, 200)

    def test_closed_match_does_not_start(self):
        response = self.left.post(
            "/api/match/start",
            json={
                "config": "games/food_match.json",
                "map_id": "food",
                "node_id": "match",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.left.get("/api/progress").json(), {"maps": {}})

    def _open_food_match(self, client):
        client.put("/api/progress", json={"maps": {"food": {"explore": "done"}}})
        started = client.post(
            "/api/match/start",
            json={
                "config": "games/food_match.json",
                "map_id": "food",
                "node_id": "match",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)
        body = started.json()
        self._assert_no_correct(body)
        self.assertTrue(body["round"]["subject"]["audio"])
        return body["round"]

    def _finish(self, client, rnd):
        guard = 0
        while rnd is not None:
            guard += 1
            self.assertLess(guard, 40)
            correct = self.relations[rnd["subject"]["id"]]["eats"]
            answered = client.post("/api/match/answer", json={"option_id": correct})
            self.assertEqual(answered.status_code, 200, answered.text)
            body = answered.json()
            self.assertTrue(body["ok"])
            self._assert_no_correct(body)
            if body["finished"]:
                return
            rnd = body["round"]
        self.fail("match ended without finished")

    def test_match_hides_the_answer_and_finishes_one_cookie(self):
        rnd = self._open_food_match(self.left)
        self._open_food_match(self.right)
        wrong_id = next(
            option["id"]
            for option in rnd["options"]
            if option["id"] != self.relations[rnd["subject"]["id"]]["eats"]
        )
        missed = self.left.post("/api/match/answer", json={"option_id": wrong_id})
        self.assertEqual(missed.status_code, 200)
        self.assertFalse(missed.json()["ok"])
        self.assertIsNotNone(missed.json()["flip"])
        self._assert_no_correct(missed.json())
        self.assertNotEqual(
            self.left.get("/api/progress").json()["maps"]["food"].get("match"),
            "done",
        )
        alone = self.right.post("/api/match/answer", json={"option_id": "not-in-round"})
        self.assertEqual(alone.status_code, 400)
        self._finish(self.left, rnd)
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["food"]["match"],
            "done",
        )
        other = self.right.get("/api/progress").json()["maps"]["food"]
        self.assertNotEqual(other.get("match"), "done")
        food_theme = self.left.get("/api/menu").json()["themes"][0]
        self.assertFalse(food_theme["done"])
        self.assertGreaterEqual(food_theme["done_count"], 1)
        self.assertEqual(food_theme["node_count"], 5)

    def _explore_start(self, client, map_id="food"):
        started = client.post(
            "/api/explore/start",
            json={"map_id": map_id, "node_id": "explore"},
        )
        self.assertEqual(started.status_code, 200, started.text)
        body = started.json()
        self._assert_no_correct(body)
        return body

    def test_explore_opens_match_and_cookies_stay_apart(self):
        closed = self.left.post(
            "/api/match/start",
            json={
                "config": "games/food_match.json",
                "map_id": "food",
                "node_id": "match",
            },
        )
        self.assertEqual(closed.status_code, 403)
        body = self._explore_start(self.left)
        required = [card["id"] for card in body["cards"] if not card["locked"]]
        self.assertTrue(required)
        self.assertEqual(body["required"], len(required))
        early = self.left.post("/api/explore/complete", json={"opened": required[:1]})
        self.assertEqual(early.status_code, 400)
        done = self.left.post("/api/explore/complete", json={"opened": required})
        self.assertEqual(done.status_code, 200, done.text)
        nodes = self.left.get("/api/maps/food").json()["nodes"]
        match = next(node for node in nodes if node["id"] == "match")
        self.assertTrue(match["playable"])
        self.assertTrue(match["launch"])
        other = self.right.get("/api/maps/food").json()["nodes"]
        other_match = next(node for node in other if node["id"] == "match")
        self.assertFalse(other_match["playable"])
        self.assertFalse(other_match["launch"])
        stranger = self.right.post("/api/explore/complete", json={"opened": required})
        self.assertEqual(stranger.status_code, 409)

    def _seed(self, client, mapping):
        saved = client.put("/api/progress", json={"maps": mapping})
        self.assertEqual(saved.status_code, 200, saved.text)

    def test_closed_drag_and_finish_do_not_start(self):
        drag = self.left.post(
            "/api/drag/start",
            json={
                "config": "games/food_drag.json",
                "map_id": "food",
                "node_id": "drag",
            },
        )
        self.assertEqual(drag.status_code, 403)
        finish = self.left.post(
            "/api/finish/start",
            json={
                "config": "games/food_finish.json",
                "map_id": "food",
                "node_id": "finish",
            },
        )
        self.assertEqual(finish.status_code, 403)

    def test_food_drag_hides_mapping_and_finishes(self):
        self._seed(
            self.left,
            {
                "food": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                }
            },
        )
        started = self.left.post(
            "/api/drag/start",
            json={
                "config": "games/food_drag.json",
                "map_id": "food",
                "node_id": "drag",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)
        body = started.json()
        self._assert_no_correct(body)
        self.assertEqual(body["round"]["direction"], "related_onto_subject")
        sid = self._sid(self.left)
        guard = 0
        while True:
            guard += 1
            self.assertLess(guard, 40)
            mapping = dict(DRAG_RUNS[sid].current["mapping"])
            piece_id = next(iter(mapping.values()))
            target_id = next(
                target for target, piece in mapping.items() if piece == piece_id
            )
            wrong = next(
                (
                    piece["id"]
                    for piece in body["round"]["pieces"]
                    if piece["id"] != piece_id
                ),
                None,
            )
            if wrong:
                missed = self.left.post(
                    "/api/drag/drop",
                    json={"piece_id": wrong, "target_id": target_id},
                )
                self.assertEqual(missed.status_code, 200, missed.text)
                self.assertFalse(missed.json()["ok"])
                self._assert_no_correct(missed.json())
            for target_id, piece_id in mapping.items():
                dropped = self.left.post(
                    "/api/drag/drop",
                    json={"piece_id": piece_id, "target_id": target_id},
                )
                self.assertEqual(dropped.status_code, 200, dropped.text)
                result = dropped.json()
                self.assertTrue(result["ok"])
                self._assert_no_correct(result)
            if result["finished"]:
                break
            body = {"round": result["round"]}
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["food"]["drag"],
            "done",
        )

    def test_food_assemble_hides_mapping(self):
        self._seed(
            self.left,
            {
                "food": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                    "drag": "done",
                }
            },
        )
        started = self.left.post(
            "/api/finish/start",
            json={
                "config": "games/food_finish.json",
                "map_id": "food",
                "node_id": "finish",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)
        self._assert_no_correct(started.json())
        self.assertEqual(started.json()["round"]["mode"], "assemble")
        sid = self._sid(self.left)
        mapping = dict(FINISH_RUNS[sid].current["mapping"])
        animal_id, food_id = next(iter(mapping.items()))
        dropped = self.left.post(
            "/api/finish/drop",
            json={"piece_id": food_id, "target_id": animal_id},
        )
        self.assertEqual(dropped.status_code, 200, dropped.text)
        self.assertTrue(dropped.json()["ok"])
        self._assert_no_correct(dropped.json())
        self.assertGreaterEqual(len(dropped.json()["audio"]), 2)

    def test_home_settle_and_baby_memory_round(self):
        self._seed(
            self.left,
            {
                "food": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                    "drag": "done",
                    "finish": "done",
                },
                "home": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                    "drag": "done",
                    "finish": "done",
                },
                "baby": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                    "drag": "done",
                },
            },
        )
        started = self.left.post(
            "/api/finish/start",
            json={
                "config": "games/home_finish.json",
                "map_id": "home",
                "node_id": "finish",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)
        body = started.json()
        self._assert_no_correct(body)
        self.assertEqual(body["round"]["mode"], "settle")
        self.assertIsNotNone(body["round"]["prompt"])
        sid = self._sid(self.left)
        mapping = dict(FINISH_RUNS[sid].current["mapping"])
        animal_id, home_id = next(iter(mapping.items()))
        dropped = self.left.post(
            "/api/finish/drop",
            json={"piece_id": animal_id, "target_id": home_id},
        )
        self.assertEqual(dropped.status_code, 200, dropped.text)
        self.assertTrue(dropped.json()["ok"])
        self._assert_no_correct(dropped.json())

        started = self.left.post(
            "/api/finish/start",
            json={
                "config": "games/baby_finish.json",
                "map_id": "baby",
                "node_id": "finish",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)
        body = started.json()
        self._assert_no_correct(body)
        self.assertEqual(body["round"]["mode"], "memory")
        for card in body["round"]["cards"]:
            self.assertIsNone(card["face"])
            self.assertNotIn("entity_id", card)
            self.assertNotIn("animal", card)
        sid = self._sid(self.left)
        deck = FINISH_RUNS[sid].deck
        first = deck[0]
        pair = next(
            item
            for item in deck[1:]
            if item["animal"] == first["animal"] and item["id"] != first["id"]
        )
        opened = self.left.post("/api/finish/flip", json={"card_id": first["id"]})
        self.assertEqual(opened.status_code, 200, opened.text)
        self.assertIsNotNone(opened.json()["face"])
        matched = self.left.post("/api/finish/flip", json={"card_id": pair["id"]})
        self.assertEqual(matched.status_code, 200, matched.text)
        self.assertTrue(matched.json()["match"])
        self._assert_no_correct(matched.json())

    def test_play_mode_is_remembered_and_reset_keeps_it(self):
        empty = self.left.get("/api/play-mode")
        self.assertEqual(empty.status_code, 200)
        self.assertIsNone(empty.json()["mode"])
        saved = self.left.put("/api/play-mode", json={"mode": "overview"})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["mode"], "overview")
        self.left.put(
            "/api/progress",
            json={"maps": {"food": {"explore": "done"}}},
        )
        cleared = self.left.post("/api/progress/reset")
        self.assertEqual(cleared.json(), {"maps": {}})
        self.assertEqual(self.left.get("/api/play-mode").json()["mode"], "overview")
        other = self.right.get("/api/play-mode")
        self.assertIsNone(other.json()["mode"])

    def test_overview_opens_any_theme_and_writes_progress_like_kiosk(self):
        chosen = self.left.put("/api/play-mode", json={"mode": "overview"})
        self.assertEqual(chosen.status_code, 200, chosen.text)
        menu = self.left.get("/api/menu").json()["themes"]
        self.assertFalse(any(theme["locked"] for theme in menu))
        home = self.left.get("/api/maps/home")
        self.assertEqual(home.status_code, 200, home.text)
        nodes = home.json()["nodes"]
        self.assertTrue(all(node["playable"] for node in nodes))
        explore = next(node for node in nodes if node["id"] == "explore")
        self.assertTrue(explore["invite"])

        started = self.left.post(
            "/api/explore/start",
            json={"map_id": "home", "node_id": "explore"},
        )
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["home"]["explore"],
            "in_progress",
        )
        required = [
            card["id"] for card in started.json()["cards"] if not card["locked"]
        ]
        done = self.left.post("/api/explore/complete", json={"opened": required})
        self.assertEqual(done.status_code, 200, done.text)
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["home"]["explore"],
            "done",
        )
        after = self.left.get("/api/maps/home").json()["nodes"]
        by_id = {node["id"]: node for node in after}
        self.assertTrue(by_id["explore"]["done"])
        self.assertFalse(by_id["explore"]["invite"])
        self.assertTrue(by_id["match"]["invite"])
        self.assertTrue(all(node["playable"] for node in after))

        # Completing an out-of-order node marks it done without blocking
        # or losing the recommended next invite (first not-done in trail order).
        food_match = self.left.post(
            "/api/match/start",
            json={
                "config": "games/food_match.json",
                "map_id": "food",
                "node_id": "match",
            },
        )
        self.assertEqual(food_match.status_code, 200, food_match.text)
        self._finish(self.left, food_match.json()["round"])
        food_nodes = {
            node["id"]: node
            for node in self.left.get("/api/maps/food").json()["nodes"]
        }
        self.assertTrue(food_nodes["match"]["done"])
        self.assertTrue(food_nodes["explore"]["invite"])
        self.assertFalse(food_nodes["match"]["invite"])
        self.assertTrue(all(node["playable"] for node in food_nodes.values()))

    def test_overview_and_journey_keep_separate_progress_stores(self):
        # Play in Open Map: complete food/explore and home/explore.
        self.left.put("/api/play-mode", json={"mode": "overview"})
        for map_id in ("food", "home"):
            body = self._explore_start(self.left, map_id=map_id)
            required = [
                card["id"] for card in body["cards"] if not card["locked"]
            ]
            done = self.left.post(
                "/api/explore/complete", json={"opened": required}
            )
            self.assertEqual(done.status_code, 200, done.text)

        overview_progress = self.left.get("/api/progress").json()["maps"]
        self.assertEqual(overview_progress["food"]["explore"], "done")
        self.assertEqual(overview_progress["home"]["explore"], "done")

        # Start another run in overview, then switch to journey: active run is
        # dropped and journey has its own untouched (empty) progress store.
        started_before_switch = self._explore_start(self.left, map_id="baby")
        req_baby = [
            card["id"]
            for card in started_before_switch["cards"]
            if not card["locked"]
        ]
        self.left.put("/api/play-mode", json={"mode": "journey"})
        stale = self.left.post(
            "/api/explore/complete", json={"opened": req_baby}
        )
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(self.left.get("/api/progress").json(), {"maps": {}})
        self.assertEqual(self.left.get("/api/maps/home").status_code, 403)
        food_journey = {
            node["id"]: node
            for node in self.left.get("/api/maps/food").json()["nodes"]
        }
        self.assertFalse(food_journey["explore"]["done"])
        self.assertTrue(food_journey["explore"]["invite"])
        self.assertFalse(food_journey["match"]["playable"])

        # Complete food/explore in journey, then reset journey progress.
        j_body = self._explore_start(self.left, map_id="food")
        j_req = [card["id"] for card in j_body["cards"] if not card["locked"]]
        self.assertEqual(
            self.left.post(
                "/api/explore/complete", json={"opened": j_req}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.left.get("/api/progress").json(),
            {"maps": {"food": {"explore": "done"}}},
        )
        self.assertEqual(
            self.left.post("/api/progress/reset").json(), {"maps": {}}
        )

        # Switching back to Open Map restores the untouched overview progress.
        self.left.put("/api/play-mode", json={"mode": "overview"})
        restored = self.left.get("/api/progress").json()["maps"]
        self.assertEqual(restored["food"]["explore"], "done")
        self.assertEqual(restored["home"]["explore"], "done")
        self.assertEqual(restored["baby"]["explore"], "in_progress")

        # Seed Journey again, reset Open Map, and verify Journey stays intact.
        self.left.put("/api/play-mode", json={"mode": "journey"})
        self._seed(self.left, {"food": {"explore": "done"}})
        self.left.put("/api/play-mode", json={"mode": "overview"})
        self.assertEqual(
            self.left.post("/api/progress/reset").json(), {"maps": {}}
        )
        self.left.put("/api/play-mode", json={"mode": "journey"})
        self.assertEqual(
            self.left.get("/api/progress").json(),
            {"maps": {"food": {"explore": "done"}}},
        )

    def test_journey_writes_progress_and_unlocks_the_next_theme(self):
        chosen = self.left.put("/api/play-mode", json={"mode": "journey"})
        self.assertEqual(chosen.status_code, 200, chosen.text)
        body = self._explore_start(self.left)
        required = [card["id"] for card in body["cards"] if not card["locked"]]
        done = self.left.post("/api/explore/complete", json={"opened": required})
        self.assertEqual(done.status_code, 200, done.text)
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["food"]["explore"],
            "done",
        )
        self._seed(
            self.left,
            {
                "food": {
                    "explore": "done",
                    "match": "done",
                    "reverse": "done",
                    "drag": "done",
                    "finish": "done",
                }
            },
        )
        menu = self.left.get("/api/menu").json()["themes"]
        self.assertTrue(menu[0]["done"])
        self.assertFalse(menu[1]["locked"])
        self.assertTrue(menu[2]["locked"])
        home = self.left.get("/api/maps/home")
        self.assertEqual(home.status_code, 200, home.text)
        baby = self.left.get("/api/maps/baby")
        self.assertEqual(baby.status_code, 403)

    def test_kiosk_ignores_play_mode_and_keeps_maps_open(self):
        os.environ["KRL_BUILD"] = "kiosk"
        self.left.put("/api/play-mode", json={"mode": "journey"})
        menu = self.left.get("/api/menu").json()["themes"]
        self.assertFalse(any(theme["locked"] for theme in menu))
        home = self.left.get("/api/maps/home")
        self.assertEqual(home.status_code, 200, home.text)
        match = next(
            node for node in home.json()["nodes"] if node["id"] == "match"
        )
        self.assertTrue(match["playable"])
        started = self.left.post(
            "/api/explore/start",
            json={"map_id": "home", "node_id": "explore"},
        )
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(
            self.left.get("/api/progress").json()["maps"]["home"]["explore"],
            "in_progress",
        )
