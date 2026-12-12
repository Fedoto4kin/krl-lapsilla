"""Raster of assets/images/ui/yes.svg.

Svg draws on its own layer and ignores widget opacity, so callers use this
texture with a normal Rectangle.
"""

from kivy.graphics import ClearBuffers, ClearColor, Scale
from kivy.graphics.fbo import Fbo
from kivy.graphics.svg import Svg
from kivy.graphics.texture import Texture

from paths import asset_path

# fill="#2db848" in yes.svg
YES_MARK_RGB = (45 / 255, 184 / 255, 72 / 255)

_YES_MARK = None


def yes_mark_texture():
    global _YES_MARK
    if _YES_MARK is not None:
        return _YES_MARK
    # Large raster plus mipmaps: a 256px copy turns into visible steps
    # once a card or node draws the mark smaller or larger than that.
    side = 2048
    fbo = Fbo(size=(side, side))
    with fbo:
        # Same green as the glyph, transparent. Filtering then fades the
        # edge instead of mixing it with black.
        ClearColor(*YES_MARK_RGB, 0)
        ClearBuffers()
        Scale(side / 512, side / 512, 1)
        Svg(asset_path("assets/images/ui/yes.svg"), bezier_points=128)
    fbo.draw()
    # Fbo textures cannot grow mipmaps. Copy into one that can, so a large
    # raster still looks smooth when a card or node draws it much smaller.
    tex = Texture.create(size=(side, side), colorfmt="rgba", mipmap=True)
    tex.blit_buffer(fbo.texture.pixels, colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear_mipmap_linear"
    _YES_MARK = tex
    return tex
