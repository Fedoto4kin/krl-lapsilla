"""ProgressService: status transitions, invite order, persistence."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services.progress_service import (  # noqa: E402
    STATUS_COLORS,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_NOT_STARTED,
    ProgressService,
    display_color,
)


class ProgressServiceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self._tmp.name) / "map_progress.json")
        self.svc = ProgressService(self.path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_default_not_started(self):
        self.assertEqual(self.svc.status("food", "explore"), STATUS_NOT_STARTED)

    def test_mark_started_then_done(self):
        self.assertEqual(
            self.svc.mark_started("food", "explore"), STATUS_IN_PROGRESS
        )
        self.assertEqual(
            self.svc.mark_done("food", "explore"), STATUS_DONE
        )
        # Restart does not reopen a finished node
        self.assertEqual(
            self.svc.mark_started("food", "explore"), STATUS_DONE
        )

    def test_persists_across_instances(self):
        self.svc.mark_started("food", "match")
        self.svc.mark_done("food", "explore")
        again = ProgressService(self.path)
        self.assertEqual(again.status("food", "explore"), STATUS_DONE)
        self.assertEqual(again.status("food", "match"), STATUS_IN_PROGRESS)

    def test_file_shape(self):
        self.svc.mark_done("food", "explore")
        with open(self.path, encoding="utf-8") as f:
            raw = json.load(f)
        self.assertEqual(raw["maps"]["food"]["explore"], STATUS_DONE)

    def test_next_invite_skips_done_and_disabled(self):
        order = ["explore", "match", "reverse", "drag", "finish"]
        enabled = {"explore", "match", "reverse", "drag"}
        self.assertEqual(
            self.svc.next_invite("food", order, enabled_ids=enabled),
            "explore",
        )
        self.svc.mark_done("food", "explore")
        self.assertEqual(
            self.svc.next_invite("food", order, enabled_ids=enabled),
            "match",
        )
        self.svc.mark_done("food", "match")
        self.svc.mark_done("food", "reverse")
        self.svc.mark_done("food", "drag")
        # finish is disabled → no invite
        self.assertIsNone(
            self.svc.next_invite("food", order, enabled_ids=enabled)
        )

    def test_completed_fraction(self):
        nodes = ["explore", "match", "reverse"]
        self.assertEqual(self.svc.completed_fraction("food", nodes), 0.0)
        self.svc.mark_done("food", "explore")
        self.assertAlmostEqual(
            self.svc.completed_fraction("food", nodes), 1 / 3
        )

    def test_color_for_changes_with_status(self):
        grey = self.svc.color_for("food", "explore")
        self.svc.mark_started("food", "explore")
        yellow = self.svc.color_for("food", "explore")
        self.svc.mark_done("food", "explore")
        green = self.svc.color_for("food", "explore")
        self.assertNotEqual(grey, yellow)
        self.assertNotEqual(yellow, green)

    def test_display_color_follows_status(self):
        self.assertEqual(
            display_color(STATUS_NOT_STARTED),
            STATUS_COLORS[STATUS_NOT_STARTED],
        )
        self.assertEqual(
            display_color(STATUS_DONE),
            STATUS_COLORS[STATUS_DONE],
        )

    def test_fresh_map_invites_explore_first(self):
        """Empty progress: each theme trail starts with free exploration."""
        order = ["explore", "match", "reverse", "drag", "finish"]
        enabled = {"explore", "match", "reverse", "drag"}
        for map_id in ("food", "home", "baby"):
            self.assertEqual(
                self.svc.next_invite(map_id, order, enabled_ids=enabled),
                "explore",
            )

    def test_theme_maps_keep_independent_progress(self):
        """Completing food nodes must not move home/baby invite or colours."""
        order = ["explore", "match", "reverse", "drag", "finish"]
        self.svc.mark_done("food", "explore")
        self.svc.mark_done("food", "match")
        self.svc.mark_started("food", "reverse")

        self.assertEqual(self.svc.status("home", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.status("baby", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.next_invite("food", order), "reverse")
        self.assertEqual(self.svc.next_invite("home", order), "explore")
        self.assertEqual(self.svc.next_invite("baby", order), "explore")
        self.assertEqual(
            self.svc.color_for("food", "explore"),
            STATUS_COLORS[STATUS_DONE],
        )
        self.assertEqual(
            self.svc.color_for("home", "explore"),
            STATUS_COLORS[STATUS_NOT_STARTED],
        )

    def test_reset_map_clears_one_theme(self):
        self.svc.mark_done("food", "explore")
        self.svc.mark_done("home", "match")
        self.svc.reset_map("food")
        self.assertEqual(self.svc.status("food", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.status("home", "match"), STATUS_DONE)
        again = ProgressService(self.path)
        self.assertEqual(again.status("food", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(again.status("home", "match"), STATUS_DONE)

    def test_reset_all_clears_every_map(self):
        self.svc.mark_done("food", "explore")
        self.svc.mark_started("baby", "drag")
        self.svc.reset_all()
        self.assertEqual(self.svc.status("food", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.status("baby", "drag"), STATUS_NOT_STARTED)
        with open(self.path, encoding="utf-8") as f:
            raw = json.load(f)
        self.assertEqual(raw.get("maps"), {})

    def test_snapshot_and_restore_map(self):
        self.svc.mark_done("food", "explore")
        self.svc.mark_started("food", "match")
        self.svc.mark_done("home", "explore")
        snap = self.svc.snapshot_map("food")
        self.assertEqual(
            snap,
            {"explore": STATUS_DONE, "match": STATUS_IN_PROGRESS},
        )
        self.svc.reset_map("food")
        self.svc.mark_done("food", "drag")
        self.svc.restore_map("food", snap)
        self.assertEqual(self.svc.status("food", "explore"), STATUS_DONE)
        self.assertEqual(self.svc.status("food", "match"), STATUS_IN_PROGRESS)
        self.assertEqual(self.svc.status("food", "drag"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.status("home", "explore"), STATUS_DONE)
        again = ProgressService(self.path)
        self.assertEqual(again.status("food", "explore"), STATUS_DONE)
        self.assertEqual(again.status("food", "match"), STATUS_IN_PROGRESS)

    def test_restore_empty_snapshot_clears_map(self):
        self.svc.mark_done("food", "explore")
        self.svc.mark_done("home", "match")
        self.svc.restore_map("food", {})
        self.assertEqual(self.svc.status("food", "explore"), STATUS_NOT_STARTED)
        self.assertEqual(self.svc.status("home", "match"), STATUS_DONE)

    def test_playable_free_unlocks_all_catalog_enabled(self):
        order = ["explore", "match", "reverse", "drag", "finish"]
        enabled = {"explore", "match", "reverse", "drag"}
        for nid in order:
            self.assertEqual(
                self.svc.is_node_playable(
                    "food",
                    nid,
                    order,
                    catalog_enabled=nid in enabled,
                    unlock_free=True,
                    enabled_ids=enabled,
                ),
                nid in enabled,
            )

    def test_playable_sequential_only_invite_and_done(self):
        order = ["explore", "match", "reverse", "drag", "finish"]
        enabled = set(order)

        def playable(nid: str) -> bool:
            return self.svc.is_node_playable(
                "food",
                nid,
                order,
                catalog_enabled=True,
                unlock_free=False,
                enabled_ids=enabled,
            )

        self.assertTrue(playable("explore"))
        self.assertFalse(playable("match"))
        self.svc.mark_done("food", "explore")
        self.assertTrue(playable("explore"))
        self.assertTrue(playable("match"))
        self.assertFalse(playable("reverse"))
        self.svc.mark_started("food", "match")
        self.assertTrue(playable("match"))
        self.assertFalse(playable("drag"))

    def test_overview_unlock_matches_free_map(self):
        from core.play_mode import MODE_OVERVIEW, unlock_free
        from core.profile import AppProfile

        self.assertTrue(unlock_free(AppProfile(), MODE_OVERVIEW))
        order = ["explore", "match", "finish"]
        self.assertTrue(
            self.svc.is_node_playable(
                "food",
                "finish",
                order,
                catalog_enabled=True,
                unlock_free=True,
                enabled_ids=set(order),
            )
        )

    def test_playable_respects_catalog_disabled(self):
        order = ["explore", "match", "finish"]
        enabled = {"explore", "match"}
        self.svc.mark_done("food", "explore")
        self.svc.mark_done("food", "match")
        self.assertFalse(
            self.svc.is_node_playable(
                "food",
                "finish",
                order,
                catalog_enabled=False,
                unlock_free=False,
                enabled_ids=enabled,
            )
        )


if __name__ == "__main__":
    unittest.main()
