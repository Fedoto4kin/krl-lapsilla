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
    """Split a tray band into ``count`` equal homes (playfield space).

    Band may sit above the targets (drag сверху вниз) or elsewhere — only
    the band rect matters for home placement.
    """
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
    park_size: float,
    frac_x: float = 0.70,
    frac_y: float = 0.22,
) -> Point:
    """Bottom-left of the park icon so its center sits on the drawing.

    ``frac_x`` / ``frac_y`` are fractions of the illustration AABB (playfield
    space). Prefer lower-right (~0.70/0.22): beside the subject near the feet
    (drag-feed / match). Old pad_y anchored the *corner* and hung off the art.
    """
    park = float(park_size)
    cx = float(target_x) + float(target_w) * float(frac_x)
    cy = float(target_y) + float(target_h) * float(frac_y)
    return cx - park * 0.5, cy - park * 0.5


def park_size_for_target(
    target_w: float,
    target_h: float,
    *,
    frac: float,
    min_px: float,
    max_px: float,
) -> float:
    """Park icon side length from the target drawing — scales with fullscreen."""
    side = min(float(target_w), float(target_h)) * float(frac)
    return max(float(min_px), min(side, float(max_px)))


def clamp_park_to_rect(
    lx: float,
    ly: float,
    park_size: float,
    rect: Rect,
    *,
    inset: float = 0.0,
) -> Point:
    """Soft-clamp to the illustration AABB; overhang when icon is larger.

    Do **not** force-center when park > rect (that shoved 3→1/2/3 icons to
    mid-body on compact windows). Playfield ``clamp_park_pos`` still keeps
    the icon on-screen; ART allows a slight overlap past the drawing.
    """
    left, bottom, w, h = rect
    park = float(park_size)
    inset = float(inset)
    min_x = float(left) + inset
    min_y = float(bottom) + inset
    max_x = float(left) + float(w) - park - inset
    max_y = float(bottom) + float(h) - park - inset
    out_x = float(lx)
    out_y = float(ly)
    if max_x >= min_x:
        out_x = max(min_x, min(out_x, max_x))
    if max_y >= min_y:
        out_y = max(min_y, min(out_y, max_y))
    return out_x, out_y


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


def _park_fits_playfield(
    lx: float,
    ly: float,
    park: float,
    layer_w: float,
    layer_h: float,
    margin: float,
    *,
    epsilon: float = 0.5,
) -> bool:
    """True when preferred bottom-left survives playfield clamp without a shift."""
    cx, cy = clamp_park_pos(lx, ly, park, layer_w, layer_h, margin=margin)
    return abs(cx - float(lx)) <= epsilon and abs(cy - float(ly)) <= epsilon


def resolve_park_pos(
    target: Any,
    *,
    park_frac: float,
    park_min: float,
    park_max: float,
    frac_x: float,
    frac_y: float,
    layer_w: float,
    layer_h: float,
    edge_margin: float,
    slot_frac: float = 0.48,
) -> Tuple[Point, float]:
    """Park bottom-left + size on ``target`` (illustration, then slot column).

    Right-of-feet on the drawing, but never spill into the next 3-up column —
    the left settle/drag slot was the usual failure (icon hung into middle).

    Near the playfield right edge, shrink the icon before shifting the anchor
    left (old clamp shoved the rightmost 3-к-3 park to mid-body).
    """
    tx, ty, tw, th = illustration_park_rect(target)
    wx, wy, ww, wh = widget_playfield_rect(target)
    park = park_size_for_target(
        tw,
        th,
        frac=float(park_frac),
        min_px=float(park_min),
        max_px=float(park_max),
    )
    # Cap by the slot so PARK_SIZE_MIN cannot exceed a narrow left column.
    slot_cap = min(float(ww), float(wh)) * float(slot_frac)
    if slot_cap > 1.0:
        park = min(park, slot_cap)

    layer_w = max(float(layer_w), 1.0)
    layer_h = max(float(layer_h), 1.0)
    margin = float(edge_margin)
    min_park = float(park_min)
    fx, fy = float(frac_x), float(frac_y)
    art = (tx, ty, tw, th)
    slot = (wx, wy, ww, wh)

    def _anchor_clamped(size: float) -> Point:
        ax, ay = park_anchor_on_target(
            tx, ty, tw, th, park_size=size, frac_x=fx, frac_y=fy
        )
        ax, ay = clamp_park_to_rect(ax, ay, size, art)
        return clamp_park_to_rect(ax, ay, size, slot)

    lx, ly = _anchor_clamped(park)
    # Prefer a smaller icon over sliding the right-of-feet anchor left/up.
    while park > min_park + 0.5 and not _park_fits_playfield(
        lx, ly, park, layer_w, layer_h, margin
    ):
        park = max(min_park, park - max(2.0, park * 0.08))
        lx, ly = _anchor_clamped(park)

    lx, ly = clamp_park_pos(lx, ly, park, layer_w, layer_h, margin=margin)
    return (lx, ly), park


def homes_distinct(homes: Sequence[Point], min_delta: float = MIN_BAND_PX) -> bool:
    if len(homes) < 2:
        return True
    xs = [p[0] for p in homes]
    ys = [p[1] for p in homes]
    return (max(xs) - min(xs) >= min_delta) or (max(ys) - min(ys) >= min_delta)
