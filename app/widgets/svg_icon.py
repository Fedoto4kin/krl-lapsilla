"""SVG icon → crisp texture via cairosvg; optional stroke tint."""

from io import BytesIO
from pathlib import Path

import cairosvg
from kivy.core.image import Image as CoreImage
from kivy.uix.image import Image


_TEXTURE_CACHE: dict[tuple[str, int, str], object] = {}

# Placeholder ink in map_nodes SVG files — replaced at rasterize time.
_INK = "#14141a"


def _rgba_to_hex(color) -> str:
    parts = list(color) + [0, 0, 0]
    r, g, b = parts[:3]
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def _texture_for(path: str, px: int, tint_hex: str):
    key = (path, px, tint_hex)
    cached = _TEXTURE_CACHE.get(key)
    if cached is not None:
        return cached
    svg_text = Path(path).read_text(encoding="utf-8")
    if tint_hex.lower() != _INK.lower():
        svg_text = svg_text.replace(_INK, tint_hex).replace(_INK.upper(), tint_hex)
    png = cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), output_width=px, output_height=px)
    tex = CoreImage(BytesIO(png), ext="png").texture
    _TEXTURE_CACHE[key] = tex
    return tex


class SvgIcon(Image):
    """Displays an SVG scaled to the widget size (rasterized at 2× CSS px)."""

    def __init__(self, source: str, tint: list | None = None, **kwargs):
        kwargs.setdefault("fit_mode", "contain")
        super().__init__(**kwargs)
        self._svg_path = source
        self._tint = tint
        self.bind(size=self._reload)
        self._reload()

    def _reload(self, *_):
        if not self._svg_path:
            return
        side = max(self.width, self.height)
        px = 128 if side <= 0 else int(min(512, max(128, side * 2)))
        for step in (128, 192, 256, 384, 512):
            if px <= step:
                px = step
                break
        tint_hex = _rgba_to_hex(self._tint) if self._tint else _INK
        self.texture = _texture_for(self._svg_path, px, tint_hex)
