<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue"

import {
  SETTLE_PROMPT_MS,
  dropFinish,
  flipFinish,
  playList,
  wait,
} from "../api"
import { SNAP_MS, animatePark, pieceImageRect, targetAt } from "../drag"

const props = defineProps({
  round: { type: Object, default: null },
})
const emit = defineEmits(["round", "page", "done", "error"])

const root = ref(null)
const locked = ref(false)
const placed = ref({})
const parking = ref("")
const hover = ref("")
const faces = ref({})
const matched = ref({})
const prompt = ref(null)
const drag = reactive({ id: "", x: 0, y: 0, dx: 0, dy: 0 })
const hold = reactive({ id: "", dx: 0, dy: 0, returning: false })
let promptTimer = null

const memory = computed(() => props.round && props.round.mode === "memory")

function clearPrompt() {
  if (promptTimer) {
    clearInterval(promptTimer)
    promptTimer = null
  }
}

function armPrompt(next) {
  clearPrompt()
  prompt.value = next || null
  if (!prompt.value || !prompt.value.audio) {
    return
  }
  playList([prompt.value.audio])
  promptTimer = setInterval(() => {
    if (prompt.value && prompt.value.audio) {
      playList([prompt.value.audio])
    }
  }, SETTLE_PROMPT_MS)
}

watch(
  () => props.round,
  () => {
    placed.value = {}
    parking.value = ""
    faces.value = {}
    matched.value = {}
    hover.value = ""
    clearHold()
    armPrompt(props.round && props.round.prompt)
  },
  { immediate: true },
)

onBeforeUnmount(clearPrompt)

function clearHold() {
  hold.id = ""
  hold.dx = 0
  hold.dy = 0
  hold.returning = false
}

function pieceStyle(piece) {
  if (placed.value[piece.id] || parking.value === piece.id) {
    return { visibility: "hidden" }
  }
  if (drag.id === piece.id) {
    return {
      transform: `translate(${drag.dx}px, ${drag.dy}px)`,
      zIndex: 5,
    }
  }
  if (hold.id === piece.id) {
    return {
      transform: `translate(${hold.dx}px, ${hold.dy}px)`,
      zIndex: 5,
      transition: hold.returning ? `transform ${SNAP_MS}ms ease` : "none",
    }
  }
  return {}
}

function beginHold() {
  hold.id = drag.id
  hold.dx = drag.dx
  hold.dy = drag.dy
  hold.returning = false
  drag.id = ""
  drag.dx = 0
  drag.dy = 0
}

async function snapHome() {
  if (!hold.id) {
    return
  }
  hold.returning = true
  await nextTick()
  hold.dx = 0
  hold.dy = 0
  await wait(SNAP_MS)
  clearHold()
}

function filled(targetId) {
  return Object.values(placed.value).includes(targetId)
}

function parkedImage(targetId) {
  const pieceId = Object.keys(placed.value).find(
    (id) => placed.value[id] === targetId,
  )
  const piece = (props.round.pieces || []).find((item) => item.id === pieceId)
  return piece ? piece.image : ""
}

function onDown(event, piece) {
  if (locked.value || placed.value[piece.id] || hold.id) {
    return
  }
  event.preventDefault()
  clearPrompt()
  drag.id = piece.id
  drag.x = event.clientX
  drag.y = event.clientY
  drag.dx = 0
  drag.dy = 0
  event.currentTarget.setPointerCapture(event.pointerId)
}

function onMove(event) {
  if (!drag.id) {
    return
  }
  drag.dx = event.clientX - drag.x
  drag.dy = event.clientY - drag.y
  hover.value = targetAt(event.clientX, event.clientY, root.value) || ""
}

async function onUp(event, piece) {
  if (drag.id !== piece.id) {
    return
  }
  const targetId = targetAt(event.clientX, event.clientY, root.value)
  beginHold()
  hover.value = ""
  if (!targetId) {
    await snapHome()
    armPrompt(prompt.value)
    return
  }
  locked.value = true
  try {
    const result = await dropFinish(piece.id, targetId)
    if (!result.ok) {
      await playList(result.audio)
      await snapHome()
      armPrompt(result.prompt || prompt.value)
      return
    }
    await nextTick()
    const chip = root.value && root.value.querySelector(`[data-piece="${piece.id}"]`)
    const slot =
      root.value && root.value.querySelector(`[data-target="${targetId}"]`)
    const from = pieceImageRect(chip)
    parking.value = piece.id
    const stopPark = await animatePark(piece.image, from, slot)
    parking.value = ""
    clearHold()
    placed.value = { ...placed.value, [piece.id]: targetId }
    await nextTick()
    if (stopPark) {
      stopPark()
    }
    await playList(result.audio)
    if (result.finished) {
      clearPrompt()
      emit("done")
      return
    }
    if (result.page_done && result.round) {
      emit("round", result.round)
      return
    }
    armPrompt(result.prompt)
  } catch (err) {
    parking.value = ""
    clearHold()
    emit("error", err.message)
  } finally {
    locked.value = false
  }
}

async function flip(card) {
  if (locked.value || matched.value[card.id] || faces.value[card.id]) {
    return
  }
  locked.value = true
  try {
    const result = await flipFinish(card.id)
    faces.value = { ...faces.value, [card.id]: result.face }
    await playList(result.audio)
    if (result.match) {
      matched.value = {
        ...matched.value,
        [card.id]: true,
        [result.first_id]: true,
      }
    } else if (result.close && result.close.length) {
      await wait(700)
      const next = { ...faces.value }
      for (const id of result.close) {
        delete next[id]
      }
      faces.value = next
    }
    if (result.finished) {
      emit("done")
      return
    }
    if (result.page_done && result.round) {
      emit("page", result.round)
    }
  } catch (err) {
    emit("error", err.message)
  } finally {
    locked.value = false
  }
}

async function dropFailed(err) {
  parking.value = ""
  clearHold()
  emit("error", err.message)
}
</script>

<template>
  <main v-if="round && memory" class="memory">
    <button
      v-for="card in round.cards"
      :key="card.id"
      class="memory-card"
      :class="{ up: faces[card.id], matched: matched[card.id] }"
      type="button"
      @click="flip(card)"
    >
      <template v-if="faces[card.id]">
        <img :src="faces[card.id].image" alt="" />
        <span>{{ faces[card.id].krl }}</span>
      </template>
      <span v-else class="shirt">?</span>
    </button>
  </main>
  <main v-else-if="round" ref="root" class="drag finish">
    <div class="band pieces">
      <button
        v-for="piece in round.pieces"
        :key="piece.id"
        class="chip"
        type="button"
        :data-piece="piece.id"
        :style="pieceStyle(piece)"
        @pointerdown="onDown($event, piece)"
        @pointermove="onMove"
        @pointerup="onUp($event, piece)"
      >
        <img :src="piece.image" alt="" />
        <span>{{ piece.krl }}</span>
      </button>
    </div>
    <div class="band targets">
      <button
        v-for="target in round.targets"
        :key="target.id"
        class="slot"
        :class="{ hover: hover === target.id, filled: filled(target.id) }"
        type="button"
        :data-target="target.id"
      >
        <img :src="target.image" alt="" />
        <span>{{ target.krl }}</span>
        <img
          v-if="filled(target.id)"
          class="park"
          :src="parkedImage(target.id)"
          alt=""
        />
      </button>
    </div>
  </main>
</template>
