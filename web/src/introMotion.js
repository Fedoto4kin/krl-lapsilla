/** Same sky and ground motion as the Kivy intro. Web has no kiosk margin or footer. */

const GROUND = [
  ["tracks_mirror", 0.07, 0.27, 0.06, 0.014, 15.0, 0.6, 0.006, 21.0, 1.1],
  ["pines_pair", 0.09, 0.49, 0.19, 0.006, 18.0, 0.4, 0.005, 11.0, 1.8],
  ["pines_hill", 0.8, 0.69, 0.18, 0.005, 22.0, 1.3, 0.004, 14.0, 0.2],
  ["deer", 0.78, 0.32, 0.14, 0.012, 16.0, 2.2, 0.011, 9.0, 2.8],
  ["deer_mirror", 0.96, 0.236, 0.147, 0.012, 17.0, 0.4, 0.011, 10.5, 1.1],
  ["tracks", 0.94, 0.56, 0.08, 0.014, 15.0, 0.6, 0.006, 21.0, 1.1],
  ["hill_water", 0.3, 0.21, 0.24, 0.007, 26.0, 0.7, 0.003, 19.0, 1.4],
  ["fish_mirror", 0.39, 0.18, 0.11, 0.022, 13.0, 1.7, 0.014, 7.5, 0.5],
]

const DEER_HOOF = 18 / 168
const PINES_HILL_NUDGE = 2 / 3
const BIRD_SIZE = 0.11
const BIRD_SPEED = 0.045
const BIRD_Y_SPAN = 0.25
const BIRD_PAIR_CHANCE = 0.25
const ARC_RADIUS = 1.25
const ARC_CY = -0.31
const ARC_PASS = 120
const SKY_GAP_FRAC = 0.1
const SUN_START = 0.28
const BODY_SIZE = 0.13

function sideOf(frac, width, height) {
  const short = Math.min(width, height)
  return Math.min(280, Math.max(56, frac * short))
}

function skyEdges(width, height) {
  const radius = height * ARC_RADIUS
  const cx = width * 0.5
  const edge = (xEdge) => {
    const dx = xEdge - cx
    const disc = radius * radius - dx * dx
    if (disc <= 0) {
      return dx < 0 ? Math.PI : 0
    }
    return Math.atan2(Math.sqrt(disc), dx)
  }
  let left = edge(0)
  let right = edge(width)
  if (left < right) {
    const swap = left
    left = right
    right = swap
  }
  return { cx, radius, left, right, cy: height * ARC_CY }
}

export function startIntroMotion(nodes) {
  const birds = [
    { el: nodes.bird, edge: "left", mode: "idle" },
    { el: nodes.birdMirror, edge: "right", mode: "idle" },
  ]
  const t0 = performance.now()
  let frame = 0

  function placeBird(bird, t, width, height) {
    const el = bird.el
    if (!el) {
      return
    }
    if (bird.mode !== "fly") {
      el.style.opacity = "0"
      return
    }
    const side = sideOf(BIRD_SIZE, width, height)
    const flown = width * BIRD_SPEED * (t - bird.t0)
    const cx = bird.ox * width + Math.cos(bird.angle) * flown
    const cy = bird.oy * height + Math.sin(bird.angle) * flown
    el.style.width = `${side}px`
    el.style.height = `${side}px`
    el.style.left = `${cx - side * 0.5}px`
    el.style.bottom = `${cy - side * 0.5}px`
    el.style.opacity = "1"
    const margin = side * 0.8
    const off =
      cx < -margin || cx > width + margin || cy < -margin || cy > height + margin
    if (off && t - bird.t0 > 0.4) {
      bird.mode = "idle"
      el.style.opacity = "0"
    }
  }

  function launch(bird, t, width, height) {
    bird.mode = "fly"
    bird.t0 = t
    bird.opened = false
    bird.oy = Math.min(0.85, Math.max(0.15, 0.5 + (Math.random() * 2 - 1) * BIRD_Y_SPAN))
    const base = Math.atan2(height, width)
    const spread = (Math.random() * 2 - 1) * (base / 3)
    if (bird.edge === "left") {
      bird.ox = 0
      bird.angle = base + spread
    } else {
      bird.ox = 1
      bird.angle = Math.PI - (base + spread)
    }
  }

  function hold(bird, t, delay) {
    bird.mode = "hold"
    bird.go = t + delay
    if (bird.el) {
      bird.el.style.opacity = "0"
    }
  }

  function placeBody(el, ang, sky, side) {
    if (!el) {
      return
    }
    const turn = ((ang % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)
    let inset
    if (sky.right <= turn && turn <= sky.left) {
      inset = Math.min(turn - sky.right, sky.left - turn)
    } else if (turn > sky.left) {
      inset = sky.left - turn
    } else {
      inset = turn - sky.right
    }
    const pad = (side * 0.55) / sky.radius
    const opacity = pad <= 0 ? (inset >= 0 ? 1 : 0) : Math.max(0, Math.min(1, (inset + pad) / pad))
    const px = sky.cx + sky.radius * Math.cos(ang)
    const py = sky.cy + sky.radius * Math.sin(ang)
    el.style.width = `${side}px`
    el.style.height = `${side}px`
    el.style.left = `${px - side * 0.5}px`
    el.style.bottom = `${py - side * 0.5}px`
    el.style.opacity = String(opacity)
  }

  function tick(now) {
    const box = nodes.root.getBoundingClientRect()
    const width = box.width
    const height = box.height
    const t = (now - t0) / 1000
    if (width > 0 && height > 0) {
      for (const row of GROUND) {
        const [id, fx, fy, frac, swayX, periodX, phaseX, swayY, periodY, phaseY] = row
        const el = nodes.ground[id]
        if (!el) {
          continue
        }
        const side = sideOf(frac, width, height)
        const shiftX = swayX * Math.sin((2 * Math.PI * t) / periodX + phaseX)
        const shiftY = swayY * Math.sin((2 * Math.PI * t) / periodY + phaseY)
        const nx = Math.min(1, Math.max(0, fx + shiftX))
        let y = fy * (height - side) + shiftY * height
        if (id === "deer_mirror") {
          y = Math.max(y, 16 - side * DEER_HOOF)
        }
        let x = nx * (width - side)
        if (id === "pines_hill") {
          x += side * PINES_HILL_NUDGE
        }
        el.style.width = `${side}px`
        el.style.height = `${side}px`
        el.style.left = `${x}px`
        el.style.bottom = `${y}px`
      }
      for (const bird of birds) {
        if (bird.mode === "fly") {
          placeBird(bird, t, width, height)
        }
      }
      const flying = birds.filter((bird) => bird.mode === "fly")
      if (flying.length === 1 && !flying[0].opened) {
        flying[0].opened = true
        const other = birds.find((bird) => bird !== flying[0])
        if (other && other.mode === "idle" && Math.random() < BIRD_PAIR_CHANCE) {
          hold(other, t, 0.4 + Math.random() * 1.6)
        }
      }
      if (flying.length === 0) {
        const holding = birds.filter((bird) => bird.mode === "hold")
        if (holding.length === 0) {
          hold(birds[Math.floor(Math.random() * birds.length)], t, 1 + Math.random() * 1.8)
        }
      }
      for (const bird of birds) {
        if (bird.mode === "hold" && t >= bird.go) {
          launch(bird, t, width, height)
        }
      }
      const sky = skyEdges(width, height)
      const span = sky.left - sky.right
      if (span >= 0.2) {
        const omega = span / ARC_PASS
        const sunAng = sky.left - span * SUN_START - omega * t
        const body = sideOf(BODY_SIZE, width, height)
        placeBody(nodes.sun, sunAng, sky, body)
        placeBody(nodes.moon, sunAng + span * (1 + SKY_GAP_FRAC), sky, body)
      }
    }
    frame = requestAnimationFrame(tick)
  }

  frame = requestAnimationFrame(tick)
  return () => cancelAnimationFrame(frame)
}
