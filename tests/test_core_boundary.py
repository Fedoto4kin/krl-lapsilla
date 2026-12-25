"""The game core must import without loading Kivy."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class CoreBoundaryTests(unittest.TestCase):
    def test_importing_core_does_not_load_kivy(self):
        script = """
import core.audio_catalog
import core.attributions
import core.drag_feed_layout
import core.drag_feed_service
import core.explore_service
import core.match_service
import core.pair_review_service
import core.paths
import core.phrases
import core.play_mode
import core.profile
import core.progress_service
import core.registry
import core.theme_trail
assert "kivy" not in __import__("sys").modules, "kivy was imported"
"""
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT)
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            result.stderr or result.stdout,
        )
