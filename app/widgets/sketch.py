"""Hand-drawn rounded rect and the watercolor glow behind white letters."""

import math


def sketch_round_rect(x, y, w, h, r, wobble=2.2, step=10):
    """Polyline approximating a rounded rect with hand-drawn wobble."""
    r = min(r, w * 0.5, h * 0.5)
    pts = []

    def emit(px, py, t):
        jx = math.sin(t * 1.7 + px * 0.03) * wobble
        jy = math.cos(t * 1.3 + py * 0.03) * wobble
        pts.extend([px + jx, py + jy])

    t = 0.0
    x0, x1 = x + r, x + w - r
    n = max(int((x1 - x0) / step), 2)
    for i in range(n + 1):
        emit(x0 + (x1 - x0) * i / n, y, t)
        t += 0.35
    for i in range(1, 7):
        a = -math.pi / 2 + (math.pi / 2) * i / 6
        emit(x + w - r + math.cos(a) * r, y + r + math.sin(a) * r, t)
        t += 0.4
    y0, y1 = y + r, y + h - r
    n = max(int((y1 - y0) / step), 2)
    for i in range(1, n + 1):
        emit(x + w, y0 + (y1 - y0) * i / n, t)
        t += 0.35
    for i in range(1, 7):
        a = 0 + (math.pi / 2) * i / 6
        emit(x + w - r + math.cos(a) * r, y + h - r + math.sin(a) * r, t)
        t += 0.4
    n = max(int((x1 - x0) / step), 2)
    for i in range(1, n + 1):
        emit(x1 - (x1 - x0) * i / n, y + h, t)
        t += 0.35
    for i in range(1, 7):
        a = math.pi / 2 + (math.pi / 2) * i / 6
        emit(x + r + math.cos(a) * r, y + h - r + math.sin(a) * r, t)
        t += 0.4
    n = max(int((y1 - y0) / step), 2)
    for i in range(1, n + 1):
        emit(x, y1 - (y1 - y0) * i / n, t)
        t += 0.35
    for i in range(1, 7):
        a = math.pi + (math.pi / 2) * i / 6
        emit(x + r + math.cos(a) * r, y + r + math.sin(a) * r, t)
        t += 0.4
    return pts


def glow_from_ink(ink):
    """Saturated soft glow from ink hue (visible bloom behind white letters)."""
    r, g, b = ink[0], ink[1], ink[2]
    # Keep chroma, lift a bit so the wash stays watercolor-bright
    return (
        min(r * 0.75 + 0.2, 1),
        min(g * 0.75 + 0.2, 1),
        min(b * 0.75 + 0.2, 1),
        1,
    )
