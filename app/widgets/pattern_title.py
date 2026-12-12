"""Rounded title: Fredoka fill, Karelian geometric motifs, solid black rim.

Fredoka is OFL; see assets/fonts/Fredoka-OFL.txt. Weight 700, width 100.
The rim is a hard dilation, not Kivy's stamped outline.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.widget import Widget

from paths import asset_path

_FONT_PATH = asset_path("assets/fonts/Fredoka-Variable.ttf")
# fvar axis order is Weight, Width. 700 / 100 is Bold at normal width.
_WEIGHT = 700
_WIDTH = 100
# Fredoka's sidebearings run wide; pull each advance in by 5%.
_TRACKING = 0.95

_INK = (18, 16, 18)
_WHITE = (255, 255, 255)

# Game-select washes: node colours and the three trail colours.
# Motif stays in the same hue as the ground so the letter, not the pattern, reads.
_EMERALD = (28, 158, 117)  # 0.11, 0.62, 0.46
_SKY = (56, 138, 222)  # 0.22, 0.54, 0.87
_WINE = (163, 46, 46)  # 0.64, 0.18, 0.18
_AMBER = (186, 117, 36)  # 0.73, 0.46, 0.14
_MINT = (153, 217, 179)  # food trail 0.60, 0.85, 0.70
_HORIZON = (140, 184, 235)  # home trail 0.55, 0.72, 0.92
_BLUSH = (242, 191, 166)  # baby trail 0.95, 0.75, 0.65


def _mix(hue, amount: float):
    return tuple(int(_WHITE[i] * (1 - amount) + hue[i] * amount) for i in range(3))


def _cloth(hue):
    """Soft ground and a slightly deeper motif of the same colour."""
    return _mix(hue, 0.30), _mix(hue, 0.55)


_EMERALD_BG, _EMERALD_FG = _cloth(_EMERALD)
_SKY_BG, _SKY_FG = _cloth(_SKY)
_WINE_BG, _WINE_FG = _cloth(_WINE)
_AMBER_BG, _AMBER_FG = _cloth(_AMBER)
_MINT_BG, _MINT_FG = _cloth(_MINT)
_HORIZON_BG, _HORIZON_FG = _cloth(_HORIZON)
_BLUSH_BG, _BLUSH_FG = _cloth(_BLUSH)

# Same letter, same cloth. Keys are lowercase.
LETTER_STYLES = {
    "k": ("diamonds", _EMERALD_BG, _EMERALD_FG),
    "a": ("saltire", _SKY_BG, _SKY_FG),
    "r": ("meander", _AMBER_BG, _AMBER_FG),
    "i": ("sun", _WINE_BG, _WINE_FG),
    "e": ("herringbone", _MINT_BG, _MINT_FG),
    "l": ("saw", _BLUSH_BG, _BLUSH_FG),
    "n": ("duckfoot", _HORIZON_BG, _HORIZON_FG),
    "d": ("cross", _AMBER_BG, _AMBER_FG),
    "p": ("wave", _EMERALD_BG, _EMERALD_FG),
    "ä": ("diamond_dot", _WINE_BG, _WINE_FG),
    "š": ("reed", _SKY_BG, _SKY_FG),
}


def _stroke(n: int) -> int:
    return max(2, n // 7)


def tile_diamonds(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    m = n // 2
    d.line([(m, 0), (n - 1, m), (m, n - 1), (0, m), (m, 0)], fill=fg, width=w)
    return im


def tile_saltire(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    d.line([(0, 0), (n - 1, n - 1)], fill=fg, width=w)
    d.line([(n - 1, 0), (0, n - 1)], fill=fg, width=w)
    return im


def tile_meander(n, fg, bg):
    """Open square hook: background stays visible inside the letter."""
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = max(2, n // 9)
    m = max(2, n // 6)
    d.line(
        [
            (m, n - m),
            (m, m),
            (n - m, m),
            (n - m, n // 2),
            (n // 2, n // 2),
            (n // 2, n - m),
        ],
        fill=fg,
        width=w,
    )
    return im


def tile_sun(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    c = n / 2
    radius = n / 2 - w
    for i in range(8):
        ang = math.radians(i * 45)
        d.line(
            [
                (c, c),
                (c + radius * math.cos(ang), c + radius * math.sin(ang)),
            ],
            fill=fg,
            width=w,
        )
    ring = n * 0.18
    d.ellipse([c - ring, c - ring, c + ring, c + ring], outline=fg, width=w)
    return im


def tile_herringbone(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    mid = n / 2
    for y in (0, n / 4, n / 2, 3 * n / 4):
        d.line([(0, y + n / 4), (mid, y), (n - 1, y + n / 4)], fill=fg, width=w)
    return im


def tile_saw(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    teeth = 2
    tw = n / teeth
    for i in range(teeth):
        x = i * tw
        d.polygon([(x, n - 1), (x + tw / 2, 1), (x + tw, n - 1)], fill=fg)
    return im


def tile_duckfoot(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    c = n / 2
    joint = n * 0.48
    d.line([(c, n * 0.88), (c, joint)], fill=fg, width=w)
    d.line([(c, joint), (n * 0.16, n * 0.14)], fill=fg, width=w)
    d.line([(c, joint), (c, n * 0.10)], fill=fg, width=w)
    d.line([(c, joint), (n * 0.84, n * 0.14)], fill=fg, width=w)
    return im


def tile_cross(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    m = n // 2
    d.rectangle([1, 1, n - 2, n - 2], outline=fg, width=max(1, w - 1))
    d.line([(m, 2), (m, n - 3)], fill=fg, width=w)
    d.line([(2, m), (n - 3, m)], fill=fg, width=w)
    return im


def tile_wave(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    pts = []
    for i in range(n):
        y = n / 2 + math.sin(i / n * math.tau) * (n * 0.28)
        pts.append((i, y))
    d.line(pts, fill=fg, width=w)
    return im


def tile_diamond_dot(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = _stroke(n)
    m = n // 2
    d.line(
        [(m, 1), (n - 2, m), (m, n - 2), (2, m), (m, 1)],
        fill=fg,
        width=w,
    )
    r = max(2, n // 8)
    d.ellipse([m - r, m - r, m + r, m + r], fill=fg)
    return im


def tile_reed(n, fg, bg):
    im = Image.new("RGB", (n, n), bg)
    d = ImageDraw.Draw(im)
    w = max(2, n // 5)
    step = max(4, n // 2)
    for x in range(-n, n * 2, step):
        d.line([(x, n), (x + n, 0)], fill=fg, width=w)
    return im


MOTIFS = {
    "diamonds": tile_diamonds,
    "saltire": tile_saltire,
    "meander": tile_meander,
    "sun": tile_sun,
    "herringbone": tile_herringbone,
    "saw": tile_saw,
    "duckfoot": tile_duckfoot,
    "cross": tile_cross,
    "wave": tile_wave,
    "diamond_dot": tile_diamond_dot,
    "reed": tile_reed,
}


def _font(size: int) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(_FONT_PATH, size)
    font.set_variation_by_axes([_WEIGHT, _WIDTH])
    return font


def _style_for(ch: str):
    return LETTER_STYLES.get(ch.lower(), LETTER_STYLES["k"])


def _pattern(mask: Image.Image, motif: str, fg, bg, tile_n: int) -> Image.Image:
    tile = MOTIFS[motif](tile_n, fg, bg)
    pat = Image.new("RGB", mask.size, bg)
    ox = (mask.width // 2 - tile_n // 2) % tile_n
    oy = (mask.height // 2 - tile_n // 2) % tile_n
    y = -oy
    while y < mask.height:
        x = -ox
        while x < mask.width:
            pat.paste(tile, (x, y))
            x += tile_n
        y += tile_n
    return pat


def _fill_glyph(mask: Image.Image, motif: str, fg, bg, radius: int, tile_n: int):
    # A thin stem (i, l) should hold one whole motif, not a random slice.
    content_w = max(8, mask.width - 2 * (radius + 2))
    if content_w < tile_n:
        tile_n = max(12, content_w)
    pat = _pattern(mask, motif, fg, bg, tile_n)
    core = mask.point(lambda a: 255 if a >= 128 else 0)
    dilated = core
    for _ in range(radius):
        dilated = dilated.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    black = Image.new("RGBA", mask.size, (*_INK, 255))
    out.paste(black, mask=dilated)
    red, green, blue = pat.split()
    out.alpha_composite(Image.merge("RGBA", (red, green, blue, mask)))
    return out


def _render_at(text: str, size: int) -> Image.Image:
    font = _font(size)
    radius = max(2, int(round(size * 0.05)))
    pad = radius + 2
    tile_n = max(16, int(round(size * 0.32)))
    # Each rim sticks out by `radius`; leave a white channel between letters.
    gap = radius * 2 + max(2, size // 18)
    pieces = []
    cursor = 0.0
    min_top = 0
    max_bottom = 0
    min_left = 0
    for ch in text:
        if ch == " ":
            cursor += float(font.getlength(" ")) * _TRACKING
            continue
        bbox = font.getbbox(ch, anchor="ls")
        left, top, right, bottom = bbox
        gw = max(1, int(math.ceil(right - left)) + 2 * pad)
        gh = max(1, int(math.ceil(bottom - top)) + 2 * pad)
        mask = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(mask).text(
            (pad - left, pad - top), ch, font=font, fill=255, anchor="ls"
        )
        motif, bg, fg = _style_for(ch)
        glyph = _fill_glyph(mask, motif, fg, bg, radius, tile_n)
        pieces.append((glyph, cursor, left, top))
        cursor += float(font.getlength(ch)) * _TRACKING + gap
        min_top = min(min_top, top)
        max_bottom = max(max_bottom, bottom)
        min_left = min(min_left, left)
    if not pieces:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    baseline = pad - min_top
    origin = pad - min(0, min_left)
    width = int(math.ceil(cursor + origin + pad))
    height = int(math.ceil(baseline + max_bottom + pad))
    line = Image.new("RGBA", (max(width, 1), max(height, 1)), (0, 0, 0, 0))
    for glyph, pen_x, left, top in pieces:
        ox = int(round(origin + pen_x - pad + left))
        oy = int(round(baseline - pad + top))
        line.alpha_composite(glyph, (ox, oy))
    bbox = line.getbbox()
    if bbox:
        line = line.crop(bbox)
    return line


def render_pattern_title(text: str, font_size: float, max_width: float | None = None):
    """RGBA title. Shrinks the face until the line fits max_width."""
    size = max(8, int(round(font_size)))
    image = _render_at(text, size)
    if not max_width or max_width < 8:
        return image
    while image.width > max_width and size > 16:
        size = max(16, int(size * max_width / image.width))
        image = _render_at(text, size)
        if size == 16:
            break
    if image.width > max_width:
        height = max(1, int(round(image.height * max_width / image.width)))
        image = image.resize((int(max_width), height), Image.Resampling.LANCZOS)
    return image


class PatternTitle(Widget):
    """One centered line of patterned letters. Height follows the bitmap."""

    text = StringProperty("")
    font_size = NumericProperty(0)

    def __init__(self, **kwargs):
        self._sig = None
        self._tex = None
        super().__init__(**kwargs)
        with self.canvas:
            Color(1, 1, 1, 1)
            self._rect = Rectangle()
        self.bind(pos=self._place, size=self._place)
        self.bind(text=self._rebuild, font_size=self._rebuild, width=self._rebuild)
        self._rebuild()

    def _rebuild(self, *_):
        fs = float(self.font_size)
        width = float(self.width)
        if fs < 1 or width < 2 or not self.text:
            return
        sig = (self.text, round(fs, 1), round(width))
        if sig == self._sig and self._tex is not None:
            self._place()
            return
        image = render_pattern_title(self.text, fs, max_width=width)
        tex = Texture.create(size=image.size, colorfmt="rgba")
        tex.blit_buffer(image.tobytes(), colorfmt="rgba", bufferfmt="ubyte")
        tex.flip_vertical()
        tex.mag_filter = "linear"
        tex.min_filter = "linear"
        self._tex = tex
        self._rect.texture = tex
        self._sig = sig
        if abs(self.height - image.height) > 0.5:
            self.height = float(image.height)
        self._place()

    def _place(self, *_):
        tex = self._tex
        if tex is None:
            return
        tw, th = tex.size
        self._rect.size = (tw, th)
        self._rect.pos = (
            self.x + (self.width - tw) / 2.0,
            self.y + (self.height - th) / 2.0,
        )
