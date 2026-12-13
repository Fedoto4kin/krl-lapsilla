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

from server.main import app  # noqa: E402


class SessionServerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["KRL_SESSION_DIR"] = self._tmp.name
        os.environ["KRL_COOKIE_SECURE"] = "0"
        self.left = TestClient(app)
        self.right = TestClient(app)

    def tearDown(self):
        self._tmp.cleanup()
        os.environ.pop("KRL_SESSION_DIR", None)
        os.environ.pop("KRL_COOKIE_SECURE", None)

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
