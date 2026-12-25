export const PARK_MS = 280
export const SNAP_MS = 200

export function targetAt(clientX, clientY, root) {
  if (!root) {
    return null
  }
  const nodes = root.querySelectorAll("[data-target]")
  for (const node of nodes) {
    if (node.classList.contains("filled")) {
      continue
    }
    const box = node.getBoundingClientRect()
    if (
      clientX >= box.left &&
      clientX <= box.right &&
      clientY >= box.top &&
      clientY <= box.bottom
    ) {
      return node.dataset.target
    }
  }
  return null
}

export function parkDest(slot) {
  const box = slot.getBoundingClientRect()
  const width = box.width * 0.32
  const height = box.height * 0.32
  return {
    left: box.right - box.width * 0.08 - width,
    top: box.bottom - box.height * 0.18 - height,
    width,
    height,
  }
}

export function pieceImageRect(pieceEl) {
  if (!pieceEl) {
    return null
  }
  const img = pieceEl.querySelector("img") || pieceEl
  return img.getBoundingClientRect()
}

function waitMs(ms) {
  return new Promise((resolve) => {
    setTimeout(resolve, ms)
  })
}

function nextFrame() {
  return new Promise((resolve) => {
    requestAnimationFrame(() => {
      requestAnimationFrame(resolve)
    })
  })
}

export async function animatePark(imageSrc, fromRect, slot, duration = PARK_MS) {
  if (!imageSrc || !fromRect || !slot) {
    return
  }
  const to = parkDest(slot)
  const flyer = document.createElement("img")
  flyer.className = "park-flyer"
  flyer.src = imageSrc
  flyer.alt = ""
  Object.assign(flyer.style, {
    left: `${fromRect.left}px`,
    top: `${fromRect.top}px`,
    width: `${fromRect.width}px`,
    height: `${fromRect.height}px`,
    transition: `left ${duration}ms ease, top ${duration}ms ease, width ${duration}ms ease, height ${duration}ms ease`,
  })
  document.body.appendChild(flyer)
  try {
    await nextFrame()
    flyer.style.left = `${to.left}px`
    flyer.style.top = `${to.top}px`
    flyer.style.width = `${to.width}px`
    flyer.style.height = `${to.height}px`
    await waitMs(duration)
    return () => flyer.remove()
  } catch (err) {
    flyer.remove()
    throw err
  }
}
