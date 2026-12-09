"""Square map-tile layout for the game-select trail.

Tile size follows the source sheet (1024×1536, art ref ui_map_select_game.png):
a tile is `src_px` on that sheet, scaled so the sheet's width matches the
screen. Left and right drawings share a row, as they do on the sheet.
The locked order is kept, then pulled together by affinity: the sun
stays only at the top, the bird follows it, the fish sits by the water,
the deer and the tracks sit on the forest. A taller map repeats the
tail; a shorter one shrinks the column so it still fills.
"""

from paths import asset_path, load_data


# select_game_background.png
SOURCE_W = 1024
# Air between two tiles on the same side, in source pixels.
SOURCE_GAP = 28
# Opposite sides share a row, as on the sheet: the next tile starts this
# far down the taller of the pair (1 = no overlap).
OPPOSITE_STEP = 0.52
TILE_EDGE_MARGIN = 0.04
# If src_px is missing (a hand-added tile), match a mid-size sheet motif.
DEFAULT_SRC_PX = 220


def load_catalog():
    data = load_data("map_tiles.json")
    tiles = data.get("tiles") or []
    by_id = {}
    for tile in tiles:
        tid = tile.get("id")
        if not tid or tid in by_id:
            raise ValueError(f"map_tiles.json: bad or duplicate id {tid!r}")
        by_id[tid] = tile
    return by_id


def pin_sun_first(tiles):
    """Keep pin=top tiles (the sun) at the start, relative order otherwise."""
    pinned = [t for t in tiles if t.get("pin") == "top"]
    rest = [t for t in tiles if t.get("pin") != "top"]
    return pinned + rest


def _anchors(seq, group, prefer_id):
    found = [t for t in seq if t.get("group") == group]
    if prefer_id:
        found.sort(key=lambda tile: 0 if tile.get("id") == prefer_id else 1)
    return found


def _pull_to(seq, near, anchors, prefer_id=None):
    """Move each `near` tile to just after an anchor of its group.

    `prefer_id` (the pond, for the fish) wins over a closer anchor.
    Without it, a second animal takes the other anchor when one is free.
    """
    if not anchors:
        return seq
    movers = [t for t in seq if t.get("near") == near]
    for mover in movers:
        live = [a for a in anchors if a in seq and a is not mover]
        if not live:
            continue
        mi = seq.index(mover)

        def score(anchor, mi=mi, mover=mover):
            ai = seq.index(anchor)
            taken = (
                ai + 1 < len(seq)
                and seq[ai + 1] is not mover
                and seq[ai + 1].get("near") == near
            )
            if prefer_id:
                preferred = 0 if anchor.get("id") == prefer_id else 1
                return (preferred, abs(ai - mi))
            return (taken, abs(ai - mi))

        target = min(live, key=score)
        seq.remove(mover)
        seq.insert(seq.index(target) + 1, mover)
    return seq


def apply_affinity(tiles):
    """Sun at the top, bird under it, fish by the water, deer and tracks by the trees.

    The rest of the locked order stays. `near` / `group` come from the catalog.
    """
    suns = [t for t in tiles if t.get("pin") == "top"]
    birds = [t for t in tiles if t.get("near") == "top"]
    rest = [
        t for t in tiles
        if t.get("pin") != "top" and t.get("near") != "top"
    ]
    seq = suns + birds + rest
    _pull_to(seq, "forest", _anchors(seq, "forest", None))
    water = _anchors(seq, "water", "pond")
    ponds = [t for t in water if t.get("id") == "pond"]
    _pull_to(seq, "water", ponds or water, prefer_id="pond" if ponds else None)
    return seq


def _src_px(tile):
    return float(tile.get("src_px") or DEFAULT_SRC_PX)


def _column(tiles, map_w):
    """Sizes and top-down offsets at the sheet's width scale.

    Tiles on opposite sides overlap vertically, the way the sheet pairs a
    drawing on the left with one on the right. Same-side tiles stay clear.
    """
    scale = map_w / SOURCE_W
    gap = SOURCE_GAP * scale
    sides = [_src_px(t) * scale for t in tiles]
    tops = []
    y = 0.0
    for i, side in enumerate(sides):
        tops.append(y)
        if i == len(sides) - 1:
            break
        same = tiles[i].get("motif_side") == tiles[i + 1].get("motif_side")
        if same:
            step = side + gap
        else:
            step = max(side, sides[i + 1]) * OPPOSITE_STEP
        y += max(step, gap)
    height = (tops[-1] + sides[-1]) if sides else 0.0
    return sides, tops, height


def natural_height(tiles, map_w):
    if not tiles or map_w <= 0:
        return 0.0
    return _column(tiles, map_w)[2]


def tiles_for_map(sequence, map_w, map_h):
    """Full locked order, sun once at the top.

    Repeats the tail while another pass still fits at the sheet's scale.
    """
    sequence = apply_affinity(list(sequence))
    if not sequence or map_w <= 0 or map_h <= 0:
        return []
    body = sequence[1:] or sequence
    chosen = list(sequence)
    for _ in range(8):
        height = natural_height(chosen, map_w)
        if height >= map_h * 0.92:
            break
        extra = natural_height(body, map_w)
        if height + extra > map_h * 1.08 and height >= map_h * 0.72:
            break
        chosen.extend(body)
    return chosen


def _image_aspect(meta):
    """Width / height of the tile picture. Square drawings stay square."""
    path = asset_path(meta.get("image"))
    try:
        with open(path, "rb") as fh:
            header = fh.read(24)
    except OSError:
        return 1.0
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        return 1.0
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    if width <= 0 or height <= 0:
        return 1.0
    return width / height


def layout_placed(entries, catalog, map_w, map_h):
    """Place tiles by fractions of the map. x, y are the top-left.

    Height is the authored size. Width follows the picture's own
    proportions, so a square drawing is not stretched when the map is
    taller than the window.
    """
    rects = []
    for entry in entries:
        tid = entry.get("id")
        if tid not in catalog:
            raise ValueError(
                f"Unknown map tile {tid!r}. Known: {sorted(catalog)}"
            )
        h = float(entry["h"]) * map_h
        w = h * _image_aspect(catalog[tid])
        x = float(entry["x"]) * map_w
        y = map_h - float(entry["y"]) * map_h - h
        rects.append({
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "side": max(w, h),
            "meta": catalog[tid],
        })
    return rects


def layout_tiles(map_w, map_h, tiles):
    """Place tiles down the map. Index 0 is the top. Kivy y grows upward."""
    if not tiles or map_w <= 0 or map_h <= 0:
        return []
    sides, tops, height = _column(tiles, map_w)
    fit = min(1.0, map_h / height) if height > 0 else 1.0
    margin = map_w * TILE_EDGE_MARGIN
    rects = []
    for meta, side, top in zip(tiles, sides, tops):
        side *= fit
        top *= fit
        motif_side = meta.get("motif_side", "center")
        if motif_side == "left":
            x = margin
        elif motif_side == "right":
            x = map_w - margin - side
        else:
            x = (map_w - side) / 2
        # top is distance from the top of the map; Kivy y is from the bottom.
        y = map_h - top - side
        rects.append({
            "x": x,
            "y": y,
            "side": side,
            "meta": meta,
        })
    return rects


def _push_apart_axis(pts, i, j, axis, min_gap, lo, hi):
    """Move centers i/j apart on one axis, respecting [lo, hi]. True if moved."""
    delta = pts[j][axis] - pts[i][axis]
    gap = abs(delta)
    if gap >= min_gap:
        return False
    need = min_gap - gap
    sign = 1.0 if delta >= 0 else -1.0
    # How far each center can still move away from the other.
    if sign >= 0:
        room_i = pts[i][axis] - lo
        room_j = hi - pts[j][axis]
    else:
        room_i = hi - pts[i][axis]
        room_j = pts[j][axis] - lo
    room_i = max(room_i, 0.0)
    room_j = max(room_j, 0.0)
    # Prefer a split, but dump the rest onto the side that still has room
    # (top/side clamp used to eat half the nudge and leave AABB overlap).
    take_i = min(need * 0.5, room_i)
    take_j = min(need - take_i, room_j)
    take_i = min(need - take_j, room_i)
    if take_i <= 1e-9 and take_j <= 1e-9:
        return False
    pts[i][axis] -= sign * take_i
    pts[j][axis] += sign * take_j
    return True


def separate_node_positions(
    positions,
    radius,
    map_w,
    map_h,
    margin_left=0.0,
    margin_right=0.0,
):
    """Nudge centers so square hitboxes do not overlap (fullscreen radius).

    Keep square collide (ScrollView + ButtonBehavior need a stable AABB).
    When neighbours sit closer than 2*radius on both axes, push them apart
    along the larger gap axis so left zigzag nodes stop stealing taps.

    Clamp runs up front and after each nudge. A node pinned to the top/side
    edge gives its half of the gap to the free neighbour so a post-clamp
    overlap is still cleared (food trail at mid laptop sizes).

    ``margin_left`` / ``margin_right`` keep AABB clear of chrome overlays
    (kiosk shell EdgeTab on the left when ``KRL_KIOSK=1``).
    """
    if len(positions) < 2 or radius <= 0:
        return list(positions)
    r = float(radius)
    min_gap = 2.0 * r * 1.02
    x_lo = r + max(0.0, float(margin_left))
    x_hi = float(map_w) - r - max(0.0, float(margin_right))
    if x_hi < x_lo:
        x_lo = x_hi = 0.5 * (x_lo + x_hi)
    y_lo, y_hi = r, float(map_h) - r
    pts = [list(p) for p in positions]
    for p in pts:
        p[0] = min(max(p[0], x_lo), x_hi)
        p[1] = min(max(p[1], y_lo), y_hi)

    for _ in range(20):
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx = pts[j][0] - pts[i][0]
                dy = pts[j][1] - pts[i][1]
                if abs(dx) >= min_gap or abs(dy) >= min_gap:
                    continue
                # Prefer the axis that already has more separation; fall back
                # if that axis is blocked by the map edge.
                if abs(dx) >= abs(dy):
                    axes = ((0, x_lo, x_hi), (1, y_lo, y_hi))
                else:
                    axes = ((1, y_lo, y_hi), (0, x_lo, x_hi))
                for axis, lo, hi in axes:
                    if _push_apart_axis(pts, i, j, axis, min_gap, lo, hi):
                        moved = True
                        break
        if not moved:
            break
    return [(p[0], p[1]) for p in pts]


def layout_nodes(n_nodes, rects, map_w, map_h, node_radius):
    """Node centers beside the motif, on the empty side of that tile's band."""
    if n_nodes <= 0 or not rects:
        return []
    n = len(rects)
    bands = []
    for i in range(n_nodes):
        t = (i + 0.5) / n_nodes
        bands.append(min(n - 1, int(t * n)))

    counts = {}
    for b in bands:
        counts[b] = counts.get(b, 0) + 1

    top_limit = map_h - node_radius * 1.15
    bottom_limit = node_radius * 1.15
    seen = {}
    positions = []
    for i, b in enumerate(bands):
        rect = rects[b]
        k = seen.get(b, 0)
        seen[b] = k + 1
        count = counts[b]
        span = rect["side"] * 0.62
        center = rect["y"] + rect["side"] / 2
        if count == 1:
            cy = center
        else:
            cy = center + span / 2 - span * (k + 0.5) / count

        gap = node_radius * 0.35 + map_w * 0.012
        motif_side = rect["meta"].get("motif_side", "center")
        # Aim for a zigzag (about 30% / 70%), but never sit on this tile.
        if motif_side == "right":
            cx = min(map_w * 0.32, rect["x"] - gap - node_radius)
        elif motif_side == "left":
            cx = max(map_w * 0.68, rect["x"] + rect["side"] + gap + node_radius)
        else:
            left_room = rect["x"]
            right_room = map_w - (rect["x"] + rect["side"])
            if right_room >= left_room:
                cx = max(map_w * 0.68, rect["x"] + rect["side"] + gap + node_radius)
            else:
                cx = min(map_w * 0.32, rect["x"] - gap - node_radius)

        cx = _clear_of_tiles(cx, cy, node_radius, rects, map_w)
        cx = min(max(cx, node_radius * 1.05), map_w - node_radius * 1.05)
        cy = min(max(cy, bottom_limit), top_limit)
        positions.append((cx, cy))
    return positions


def _circle_hits(cx, cy, radius, rect, pad):
    x0 = rect["x"] - pad
    y0 = rect["y"] - pad
    side = rect["side"] + pad * 2
    nx = min(max(cx, x0), x0 + side)
    ny = min(max(cy, y0), y0 + side)
    return (cx - nx) ** 2 + (cy - ny) ** 2 < radius ** 2


def _clear_of_tiles(cx, cy, radius, rects, map_w):
    """Slide a node sideways until it is off every drawing it overlaps."""
    pad = radius * 0.06
    slide = radius * 0.08
    for _ in range(8):
        hit = None
        for rect in rects:
            if _circle_hits(cx, cy, radius, rect, pad=pad):
                hit = rect
                break
        if hit is None:
            return cx
        left_x = hit["x"] - radius - slide
        right_x = hit["x"] + hit["side"] + radius + slide
        cx = left_x if abs(cx - left_x) <= abs(cx - right_x) else right_x
        cx = min(max(cx, radius), map_w - radius)
    return cx


def bezier_points(p0, p1, ctrl, steps=30):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p1[0]
        y = u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p1[1]
        pts.extend((x, y))
    return pts


def _inside(x, y, rect, pad):
    return (
        rect["x"] - pad <= x <= rect["x"] + rect["side"] + pad
        and rect["y"] - pad <= y <= rect["y"] + rect["side"] + pad
    )


def _curve_hits(pts, rects, pad):
    hits = 0
    for i in range(0, len(pts), 2):
        x, y = pts[i], pts[i + 1]
        for rect in rects:
            if _inside(x, y, rect, pad):
                hits += 1
                break
    return hits


def _clearance(pts, rects):
    worst = 1e9
    for i in range(0, len(pts), 2):
        x, y = pts[i], pts[i + 1]
        for rect in rects:
            left = rect["x"] - x
            right = x - (rect["x"] + rect["side"])
            below = rect["y"] - y
            above = y - (rect["y"] + rect["side"])
            dx = max(left, right, 0)
            dy = max(below, above, 0)
            dist = (dx * dx + dy * dy) ** 0.5
            if dist < worst:
                worst = dist
    return worst


def _ctrl(p0, p1, bulge, direction):
    cx = (p0[0] + p1[0]) / 2
    cy = (p0[1] + p1[1]) / 2
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    return (cx - dy * bulge * direction, cy + dx * bulge * direction)


def trail_between(p0, p1, rects, map_w):
    """Quadratic curve from p0 to p1 that stays off the motif squares.

    Prefer a gentle bulge. A straight segment is the fallback when every
    curve would cut a drawing.
    """
    pad = max(map_w * 0.008, 4)
    best_pts = bezier_points(p0, p1, _ctrl(p0, p1, 0, 1))
    best_hits = _curve_hits(best_pts, rects, pad)

    for bulge in (0.26, 0.14):
        clear_opts = []
        for direction in (1, -1):
            pts = bezier_points(p0, p1, _ctrl(p0, p1, bulge, direction))
            hits = _curve_hits(pts, rects, pad)
            if hits < best_hits:
                best_hits = hits
                best_pts = pts
            if hits == 0:
                clear_opts.append((_clearance(pts, rects), pts))
        if clear_opts:
            clear_opts.sort(key=lambda item: item[0], reverse=True)
            return clear_opts[0][1]

    if best_hits == 0:
        return best_pts

    cy = (p0[1] + p1[1]) / 2
    via = (map_w * 0.5, cy)
    if any(_inside(via[0], via[1], r, pad) for r in rects):
        return best_pts
    return bezier_points(p0, via, _ctrl(p0, via, 0, 1)) + bezier_points(
        via, p1, _ctrl(via, p1, 0, 1)
    )
