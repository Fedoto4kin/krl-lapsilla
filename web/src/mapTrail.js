/** Quadratic trail like kiosk GameSelectScreen.bezier_points.
 *  Input/output points are sheet pixels, y grows downward.
 *  The control point is built in kiosk y-up space so the bulge matches.
 */
export function bezierPoints(p0, p1, steps = 30, direction = 1) {
  const a = [p0[0], -p0[1]]
  const b = [p1[0], -p1[1]]
  const cx = (a[0] + b[0]) / 2
  const cy = (a[1] + b[1]) / 2
  const dx = b[0] - a[0]
  const dy = b[1] - a[1]
  const ctrl = [cx - dy * 0.3 * direction, cy + dx * 0.3 * direction]
  const pts = []
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps
    const u = 1 - t
    const x = u * u * a[0] + 2 * u * t * ctrl[0] + t * t * b[0]
    const yUp = u * u * a[1] + 2 * u * t * ctrl[1] + t * t * b[1]
    pts.push([x, -yUp])
  }
  return pts
}

export function trailSegments(nodes, width, height) {
  const segs = []
  for (let i = 0; i < nodes.length - 1; i += 1) {
    const p0 = [nodes[i].x * width, nodes[i].y * height]
    const p1 = [nodes[i + 1].x * width, nodes[i + 1].y * height]
    const direction = i % 2 === 0 ? 1 : -1
    const pts = bezierPoints(p0, p1, 30, direction)
    const dots = []
    for (let s = 1; s < 6; s += 1) {
      dots.push(pts[Math.trunc((s / 6) * pts.length)])
    }
    segs.push({
      points: pts.map(([x, y]) => `${x},${y}`).join(" "),
      dots,
    })
  }
  return segs
}
