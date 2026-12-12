"""Patterned intro title: Karelian motifs, Fredoka, hard rim."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from widgets.pattern_title import (  # noqa: E402
    LETTER_STYLES,
    MOTIFS,
    render_pattern_title,
)

TITLE = "Karielan keildä lapšilla"


class PatternTitleTests(unittest.TestCase):
    def test_every_title_letter_has_its_own_cloth(self):
        letters = {ch.lower() for ch in TITLE if ch != " "}
        self.assertEqual(letters, set(LETTER_STYLES))
        for _motif, _bg, _fg in LETTER_STYLES.values():
            self.assertIn(_motif, MOTIFS)

    def test_render_fits_and_keeps_diacritics(self):
        image = render_pattern_title(TITLE, 64, max_width=900)
        self.assertEqual(image.mode, "RGBA")
        self.assertLessEqual(image.width, 900)
        self.assertIsNotNone(image.getbbox())
        # Dots and caron make ä/š taller than a plain x-height line.
        plain = render_pattern_title("aaaa", 64)
        marked = render_pattern_title("äšäš", 64)
        self.assertGreater(marked.height, plain.height)

    def test_rim_is_opaque_black_around_color(self):
        image = render_pattern_title("k", 72)
        colors = image.getcolors(image.width * image.height)
        self.assertIsNotNone(colors)
        opaque = [rgba for _count, rgba in colors if rgba[3] == 255]
        self.assertTrue(any(rgb[:3] == (18, 16, 18) for rgb in opaque))
        self.assertTrue(any(max(rgb[:3]) - min(rgb[:3]) > 40 for rgb in opaque))


if __name__ == "__main__":
    unittest.main()
