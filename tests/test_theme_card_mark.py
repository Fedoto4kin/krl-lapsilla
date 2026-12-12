"""Done-mark is laid out like the card icons: size_hint + pos_hint."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from kivy.uix.floatlayout import FloatLayout  # noqa: E402

from widgets.theme_card import ThemeCard  # noqa: E402
from widgets.yes_mark import yes_mark_texture  # noqa: E402


class ThemeCardMarkTests(unittest.TestCase):
    def _card(self, size, pos):
        host = FloatLayout(size=(800, 600))
        card = ThemeCard(size_hint=(None, None), size=size, pos=pos)
        host.add_widget(card)
        card.do_layout()
        return card

    def _assert_hint_corner(self, card):
        mark = card._mark
        self.assertEqual(mark.pos_hint, {"x": 0.08, "top": 0.92})
        self.assertAlmostEqual(mark.size_hint[0], 0.11 * 1.7, delta=0.0001)
        self.assertAlmostEqual(mark.size_hint[1], 0.09 * 1.7, delta=0.0001)
        self.assertAlmostEqual(mark.x, card.x + card.width * 0.08, delta=1)
        self.assertAlmostEqual(mark.top, card.y + card.height * 0.92, delta=1)
        self.assertAlmostEqual(mark.width, card.width * 0.11 * 1.7, delta=1)
        self.assertAlmostEqual(mark.height, card.height * 0.09 * 1.7, delta=1)
        tex = mark._rect.texture
        aspect = tex.width / tex.height
        self.assertAlmostEqual(mark._rect.size[0] / mark._rect.size[1], aspect, delta=0.01)
        self.assertLessEqual(mark._rect.size[0], mark.width + 0.1)
        self.assertLessEqual(mark._rect.size[1], mark.height + 0.1)
        self.assertAlmostEqual(mark._rect.pos[0], mark.x, delta=0.1)
        self.assertAlmostEqual(mark._rect.pos[1] + mark._rect.size[1], mark.top, delta=0.1)

    def test_layout_puts_the_mark_in_the_corner(self):
        card = self._card((300, 400), (250, 120))
        card.done = True
        card.do_layout()
        self.assertEqual(card._mark.opacity, 1)
        self._assert_hint_corner(card)

    def test_mark_follows_card_when_it_moves_and_resizes(self):
        card = self._card((300, 400), (250, 120))
        card.done = True
        card.pos = (40, 310)
        card.size = (220, 260)
        card.do_layout()
        self._assert_hint_corner(card)

    def test_clearing_done_hides_the_mark(self):
        card = self._card((300, 400), (250, 120))
        card.done = True
        card.done = False
        self.assertEqual(card._mark.opacity, 0)
        self.assertEqual(_check_pixels(card), 0)
        card.done = True
        self.assertGreater(_check_pixels(card), 0)


class YesMarkTextureTests(unittest.TestCase):
    def test_texture_is_supersampled_and_mipmapped(self):
        tex = yes_mark_texture()
        self.assertGreaterEqual(tex.width, 1024)
        self.assertGreaterEqual(tex.height, 1024)
        self.assertEqual(tex.mag_filter, "linear")
        self.assertEqual(tex.min_filter, "linear_mipmap_linear")


def _check_pixels(card):
    """Pixels of the yes.svg green (#2db848), ignoring faded copies."""
    image = card.export_as_image()
    data = bytes(image.texture.pixels)
    count = 0
    for i in range(0, len(data), 4):
        red, green, blue, alpha = data[i:i + 4]
        if alpha > 200 and green == 184 and red == 45 and blue == 72:
            count += 1
    return count


if __name__ == "__main__":
    unittest.main()
