"""DragFeed geometry — playfield-space only, no to_window for layout/hit.

Kivy traps that caused the fix/break cycle:
- BoxLayout writes child.pos in the *parent's parent* space (includes layout.x/y).
- Widget.to_window(x,y) with default initial=True treats (x,y) as *parent* coords,
  so to_window(0,0) on every BoxLayout child returns the same point — foods stack.

Contract: playfield is a FloatLayout; column/rows are BoxLayouts under it; food
cards are direct children of playfield. Then animal.pos and foods_band.pos are
already in playfield coordinates — compare and place with plain arithmetic.
"""

from __future__ import annotations

from typing import Any, Iterable, List, Optional, Sequence, Tuple

Rect = Tuple[float, float, float, float]  # x, y, w, h
Point = Tuple[float, float]
Size = Tuple[float, float]
Home = Tuple[Point, Size]

MIN_BAND_PX = 8.0


def band_layout_ready(band_w: float, band_h: float, min_px: float = MIN_BAND_PX) -> bool:
    return float(band_w) >= min_px and float(band_h) >= min_px


def home_rects_in_band(
    band_x: float,
    band_y: float,
    band_w: float,
    band_h: float,
    count: int,
    spacing: float,
    min_px: float = MIN_BAND_PX,
) -> Optional[List[Home]]:
    """Split a bottom band into ``count`` equal homes (playfield space)."""
    if count <= 0 or not band_layout_ready(band_w, band_h, min_px):
        return None
    gap = float(spacing) * (count - 1) if count > 1 else 0.0
    slot_w = (float(band_w) - gap) / float(count)
    if slot_w < min_px:
        return None
    x0 = float(band_x)
    y0 = float(band_y)
    h = float(band_h)
    sp = float(spacing)
    return [
        ((x0 + i * (slot_w + sp), y0), (slot_w, h))
        for i in range(count)
    ]


def should_sync_home(*, dragging: bool, placed: bool) -> bool:
    return not dragging and not placed


def widget_playfield_rect(widget: Any) -> Rect:
    """Full widget AABB already in playfield space (BoxLayout under playfield)."""
    return (
        float(widget.x),
        float(widget.y),
        float(widget.width),
        float(widget.height),
    )


def illustration_park_rect(target: Any) -> Rect:
    """Drawn image AABB when target is a LabeledImage; else the full widget.

    Match subjects span the row width; parking on widget bounds puts the icon
    far from the centered animal. Prefer the keep_ratio texture box.
    """
    img = getattr(target, "_img", None)
    if img is not None:
        try:
            nw, nh = img.norm_image_size
            nw, nh = float(nw), float(nh)
        except (AttributeError, TypeError, ValueError):
            nw = nh = 0.0
        if nw > 1.0 and nh > 1.0:
            return (
                float(img.center_x) - nw / 2.0,
                float(img.center_y) - nh / 2.0,
                nw,
                nh,
            )
    return widget_playfield_rect(target)


def point_in_aabb(px: float, py: float, aabb: Rect) -> bool:
    left, bottom, w, h = aabb
    return left <= px <= left + w and bottom <= py <= bottom + h


def hit_target_id(
    point: Point,
    targets: Iterable[Tuple[str, Rect]],
) -> Optional[str]:
    """First target whose AABB contains point (full card = image + label)."""
    px, py = point
    for target_id, aabb in targets:
        if point_in_aabb(px, py, aabb):
            return target_id
    return None


def hit_target_playfield(
    card_center: Point,
    targets: Iterable[Tuple[str, Any]],
) -> Optional[str]:
    """Hit-test food center vs full animal widgets; all in playfield space."""
    rects = ((tid, widget_playfield_rect(w)) for tid, w in targets)
    return hit_target_id(card_center, rects)


def park_anchor_on_target(
    target_x: float,
    target_y: float,
    target_w: float,
    target_h: float,
    *,
    frac_x: float = 0.70,
    pad_y: float = 8.0,
) -> Point:
    """Park point in playfield space: right of the name band on the target."""
    del target_h
    return float(target_x) + float(target_w) * frac_x, float(target_y) + float(pad_y)


def clamp_park_pos(
    lx: float,
    ly: float,
    park_size: float,
    layer_w: float,
    layer_h: float,
    margin: float = 4.0,
) -> Point:
    park = float(park_size)
    max_x = max(margin, float(layer_w) - park - margin)
    max_y = max(margin, float(layer_h) - park - margin)
    return (
        max(margin, min(float(lx), max_x)),
        max(margin, min(float(ly), max_y)),
    )


def homes_distinct(homes: Sequence[Point], min_delta: float = MIN_BAND_PX) -> bool:
    if len(homes) < 2:
        return True
    xs = [p[0] for p in homes]
    ys = [p[1] for p in homes]
    return (max(xs) - min(xs) >= min_delta) or (max(ys) - min(ys) >= min_delta)
