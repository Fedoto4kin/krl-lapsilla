let currentAudio = null

async function request(path, options) {
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = new Error(data.error || response.statusText)
    error.status = response.status
    throw error
  }
  return data
}

function post(path, body) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  })
}

export function getMenu() {
  return request("/api/menu")
}

export function getPlayMode() {
  return request("/api/play-mode")
}

export function putPlayMode(mode) {
  return request("/api/play-mode", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode }),
  })
}

export function resetProgress() {
  return post("/api/progress/reset")
}

export function getMap(mapId) {
  return request(`/api/maps/${encodeURIComponent(mapId)}`)
}

export function startMatch(body) {
  return post("/api/match/start", body)
}

export function answerMatch(optionId) {
  return post("/api/match/answer", { option_id: optionId })
}

export function startExplore(body) {
  return post("/api/explore/start", body)
}

export function completeExplore(opened) {
  return post("/api/explore/complete", { opened })
}

export function startDrag(body) {
  return post("/api/drag/start", body)
}

export function dropDrag(pieceId, targetId) {
  return post("/api/drag/drop", { piece_id: pieceId, target_id: targetId })
}

export function startFinish(body) {
  return post("/api/finish/start", body)
}

export function dropFinish(pieceId, targetId) {
  return post("/api/finish/drop", { piece_id: pieceId, target_id: targetId })
}

export function flipFinish(cardId) {
  return post("/api/finish/flip", { card_id: cardId })
}

export function cssColor(channels) {
  if (!channels || channels.length < 3) {
    return "transparent"
  }
  const [red, green, blue, alpha = 1] = channels
  return `rgba(${Math.round(red * 255)}, ${Math.round(green * 255)}, ${Math.round(blue * 255)}, ${alpha})`
}

export function wait(ms) {
  return new Promise((resolve) => {
    setTimeout(resolve, ms)
  })
}

export function stopAudio() {
  if (currentAudio) {
    currentAudio.pause()
    currentAudio = null
  }
}

function playOne(url) {
  return new Promise((resolve) => {
    if (!url) {
      resolve()
      return
    }
    const audio = new Audio(url)
    currentAudio = audio
    const done = () => {
      if (currentAudio === audio) {
        currentAudio = null
      }
      resolve()
    }
    audio.addEventListener("ended", done, { once: true })
    audio.addEventListener("error", done, { once: true })
    audio.addEventListener("pause", done, { once: true })
    audio.play().catch(done)
  })
}

export function playList(urls) {
  return (urls || []).reduce(
    (chain, url) => chain.then(() => playOne(url)),
    Promise.resolve(),
  )
}

export const AUTO_LEAVE_MS = 3000
export const EXPLORE_FLIP_PAUSE_MS = 120
export const SETTLE_PROMPT_MS = 3000
