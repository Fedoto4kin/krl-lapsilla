"""Raster of assets/images/ui/lock.svg.

Svg draws on its own layer and ignores widget opacity, so callers use this
texture with a normal Rectangle (same pattern as yes_mark).
"""

from kivy.graphics import ClearBuffers, ClearColor, Scale
from kivy.graphics.fbo import Fbo
from kivy.graphics.svg import Svg
from kivy.graphics.texture import Texture

from paths import asset_path

# fill="#3a3a3a" in lock.svg
LOCK_MARK_RGB = (58 / 255, 58 / 255, 58 / 255)

_LOCK_MARK = None


def lock_mark_texture():
    global _LOCK_MARK
    if _LOCK_MARK is not None:
        return _LOCK_MARK
    side = 2048
    fbo = Fbo(size=(side, side))
    with fbo:
        ClearColor(*LOCK_MARK_RGB, 0)
        ClearBuffers()
        Scale(side / 512, side / 512, 1)
        Svg(asset_path("assets/images/ui/lock.svg"), bezier_points=128)
    fbo.draw()
    tex = Texture.create(size=(side, side), colorfmt="rgba", mipmap=True)
    tex.blit_buffer(fbo.texture.pixels, colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear_mipmap_linear"
    _LOCK_MARK = tex
    return tex
