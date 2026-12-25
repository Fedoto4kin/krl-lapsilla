<script setup>
import { computed, ref } from "vue"

import {
  EXPLORE_FLIP_PAUSE_MS,
  completeExplore,
  playList,
  stopAudio,
  wait,
} from "../api"

const props = defineProps({
  cards: { type: Array, default: () => [] },
  locked: { type: Boolean, default: false },
})
const emit = defineEmits(["done", "error"])

const flipped = ref({})
const seen = ref({})
const enlarged = ref("")
const busy = ref(false)
const completed = ref(false)
const openId = ref("")

const requiredIds = computed(() =>
  props.cards.filter((card) => !card.locked).map((card) => card.id),
)

function face(card) {
  return flipped.value[card.id] ? card.back : card.front
}

async function closeCard(card) {
  flipped.value = { ...flipped.value, [card.id]: false }
  enlarged.value = ""
  openId.value = ""
}

async function tap(card) {
  if (busy.value || completed.value || props.locked || card.locked) {
    return
  }
  busy.value = true
  stopAudio()
  try {
    if (openId.value && openId.value !== card.id) {
      const prev = props.cards.find((item) => item.id === openId.value)
      if (prev) {
        await closeCard(prev)
      }
    }
    const opening = !flipped.value[card.id]
    const first = opening ? card.front : card.back
    enlarged.value = card.id
    await Promise.all([playList(first.audio ? [first.audio] : []), wait(280)])
    await wait(EXPLORE_FLIP_PAUSE_MS)
    flipped.value = { ...flipped.value, [card.id]: opening }
    const second = opening ? card.back : card.front
    await playList(second.audio ? [second.audio] : [])
    enlarged.value = ""
    if (opening) {
      openId.value = card.id
      if (!card.locked) {
        seen.value = { ...seen.value, [card.id]: true }
      }
    } else if (openId.value === card.id) {
      openId.value = ""
    }
    const opened = requiredIds.value.filter((id) => seen.value[id])
    if (requiredIds.value.length && opened.length >= requiredIds.value.length) {
      await completeExplore(opened)
      completed.value = true
      emit("done")
    }
  } catch (err) {
    emit("error", err.message)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="explore">
    <button
      v-for="card in cards"
      :key="card.id"
      class="flip"
      :class="{
        locked: card.locked,
        seen: seen[card.id],
        open: flipped[card.id],
      }"
      type="button"
      :disabled="card.locked || busy || completed || locked"
      @click="tap(card)"
    >
      <span class="flip-inner" :class="{ turned: flipped[card.id] }">
        <span class="face front">
          <img
            :class="{ enlarged: enlarged === card.id && !flipped[card.id] }"
            :src="card.front.image"
            alt=""
          />
          <span>{{ card.front.krl }}</span>
        </span>
        <span class="face back">
          <img
            :class="{ enlarged: enlarged === card.id && flipped[card.id] }"
            :src="card.back.image"
            alt=""
          />
          <span>{{ card.back.krl }}</span>
        </span>
      </span>
      <img
        v-if="seen[card.id]"
        class="stamp"
        src="/assets/images/ui/yes.svg"
        alt=""
      />
    </button>
  </main>
</template>
