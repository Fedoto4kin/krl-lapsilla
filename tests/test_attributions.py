"""Attribution copy and Novak gate."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from services import attributions as attr  # noqa: E402


class AttributionsTests(unittest.TestCase):
    def test_intro_lines_hide_novak_by_default(self):
        self.assertFalse(attr.SHOW_NOVAK_LINE)
        lines = attr.attribution_lines()
        self.assertEqual(len(lines), 2)
        self.assertIn("Егорова", lines[0])
        self.assertIn("Комиссарова", lines[1])
        self.assertTrue(all("Новак" not in line for line in lines))

    def test_novak_line_covers_lexicon_and_replies(self):
        self.assertIn("Лексика и игровые реплики", attr.NOVAK_LINE)
        self.assertIn("Новак И. П.", attr.NOVAK_LINE)
        self.assertNotIn("похвала", attr.NOVAK_LINE)

    def test_course_url_and_qr_asset(self):
        self.assertTrue(attr.COURSE_URL.startswith("https://"))
        qr = APP_ROOT / attr.COURSE_QR_ASSET
        self.assertTrue(qr.is_file(), f"missing QR asset: {qr}")


if __name__ == "__main__":
    unittest.main()
