<script setup>
import { computed, nextTick, reactive, ref } from "vue"

import { dropDrag, playList, wait } from "../api"
import { SNAP_MS, animatePark, pieceImageRect, targetAt } from "../drag"

const props = defineProps({
  round: { type: Object, default: null },
})
const emit = defineEmits(["round", "done", "error"])

const root = ref(null)
const locked = ref(false)
const placed = ref({})
const parking = ref("")
const hover = ref("")
const drag = reactive({
  id: "",
  x: 0,
  y: 0,
  dx: 0,
  dy: 0,
})
const hold = reactive({
  id: "",
  dx: 0,
  dy: 0,
  returning: false,
})

const topMinor = computed(() => {
  if (!props.round) {
    return false
  }
  return props.round.pieces.length > props.round.targets.length
})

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

function onDown(event, piece) {
  if (locked.value || placed.value[piece.id] || hold.id) {
    return
  }
  event.preventDefault()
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
  const moved = Math.hypot(event.clientX - drag.x, event.clientY - drag.y)
  beginHold()
  hover.value = ""
  if (!targetId) {
    if (moved < 8 && piece.audio) {
      clearHold()
      await playList([piece.audio])
      return
    }
    await snapHome()
    return
  }
  locked.value = true
  try {
    const result = await dropDrag(piece.id, targetId)
    if (!result.ok) {
      await playList(result.audio)
      await snapHome()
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
      emit("done")
      return
    }
    if (result.round_done && result.round) {
      await wait(250)
      placed.value = {}
      emit("round", result.round)
    }
  } catch (err) {
    parking.value = ""
    clearHold()
    emit("error", err.message)
  } finally {
    locked.value = false
  }
}

async function hear(card) {
  if (locked.value || !card.audio) {
    return
  }
  await playList([card.audio])
}
</script>

<template>
  <main
    v-if="round"
    ref="root"
    class="drag"
    :class="{ 'top-minor': topMinor, 'top-major': !topMinor }"
  >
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
        :class="{
          hover: hover === target.id,
          filled: Object.values(placed).includes(target.id),
        }"
        type="button"
        :data-target="target.id"
        @click="hear(target)"
      >
        <img :src="target.image" alt="" />
        <span>{{ target.krl }}</span>
        <img
          v-if="Object.values(placed).includes(target.id)"
          class="park"
          :src="round.pieces.find((item) => placed[item.id] === target.id)?.image"
          alt=""
        />
      </button>
    </div>
  </main>
</template>
