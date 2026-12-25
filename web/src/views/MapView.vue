<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue"

import { cssColor, getMap } from "../api"
import { trailSegments } from "../mapTrail"

const props = defineProps({
  mapId: { type: String, required: true },
  playMode: { type: String, default: null },
})
const emit = defineEmits(["open"])
const map = ref(null)
const scroller = ref(null)
const sheetEl = ref(null)
const sheetSize = ref({ w: 0, h: 0 })
const pathWidth = ref(6)
const parallaxLag = ref(0)
let sheetWatch = null
// Stronger than kiosk (0.15 / 0.75 radius): web board is narrower, so the lag
// needs a clearer depth cue while the trail and nodes stay put.
const PARALLAX_FACTOR = 0.32
const PARALLAX_LAG_RADIUS = 1.35

async function load() {
  map.value = await getMap(props.mapId)
  await nextTick()
  if (sheetWatch && sheetEl.value) {
    sheetWatch.observe(sheetEl.value)
  }
  measureSheet()
  focusInvite()
}

function focusInvite() {
  const node = scroller.value && scroller.value.querySelector(".node.invite")
  if (node) {
    node.scrollIntoView({ block: "center", inline: "nearest" })
  }
  updateParallax()
}

function measureSheet() {
  const sheet = sheetEl.value
  if (!sheet) {
    return
  }
  const w = sheet.clientWidth
  const h = sheet.clientHeight
  if (w !== sheetSize.value.w || h !== sheetSize.value.h) {
    sheetSize.value = { w, h }
  }
  const node = sheet.querySelector(".node")
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16
  const radius = node ? node.getBoundingClientRect().width / 2 : 3.25 * rem
  pathWidth.value = Math.max(0.375 * rem, radius * 0.1)
  updateParallax()
}

function updateParallax() {
  const scrollerEl = scroller.value
  const sheet = sheetEl.value
  if (!scrollerEl || !sheet) {
    parallaxLag.value = 0
    return
  }
  const node = sheet.querySelector(".node")
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16
  const radius = node ? node.getBoundingClientRect().width / 2 : 3.25 * rem
  const maxLag = radius * PARALLAX_LAG_RADIUS
  parallaxLag.value = Math.min(scrollerEl.scrollTop * PARALLAX_FACTOR, maxLag)
}

onMounted(() => {
  load()
  sheetWatch = new ResizeObserver(() => measureSheet())
})
onBeforeUnmount(() => {
  if (sheetWatch) {
    sheetWatch.disconnect()
  }
  if (scroller.value) {
    scroller.value.removeEventListener("scroll", updateParallax)
  }
})
watch(() => props.mapId, load)
watch(scroller, (el, prev) => {
  if (prev) {
    prev.removeEventListener("scroll", updateParallax)
  }
  if (el) {
    el.addEventListener("scroll", updateParallax, { passive: true })
    updateParallax()
  }
})
watch(sheetEl, (el, prev) => {
  if (!sheetWatch) {
    return
  }
  if (prev) {
    sheetWatch.unobserve(prev)
  }
  if (el) {
    sheetWatch.observe(el)
    measureSheet()
  }
})

const trailSegs = computed(() => {
  if (!map.value || !sheetSize.value.w || !sheetSize.value.h) {
    return []
  }
  return trailSegments(map.value.nodes, sheetSize.value.w, sheetSize.value.h)
})

const trailViewBox = computed(
  () => `0 0 ${sheetSize.value.w} ${sheetSize.value.h}`,
)

const trailColor = computed(() => cssColor(map.value && map.value.trail_color))

const modeIcon = computed(() =>
  props.playMode === "overview"
    ? "/assets/images/ui/mode_overview.png"
    : "/assets/images/ui/mode_journey.png",
)
const modeTitle = computed(() =>
  props.playMode === "overview" ? "Открытая карта" : "Путешествие",
)

const boardStyle = computed(() => {
  const tile = map.value && map.value.tiles.find((item) => item.w && item.h)
  const ratio = tile ? tile.h / tile.w : 2 / 3
  return {
    aspectRatio: String(ratio),
    "--parallax-lag": `${parallaxLag.value}px`,
  }
})

function nodeStyle(node) {
  const wash = node.playable ? node.color : [0.65, 0.65, 0.65, 1]
  return {
    left: `${node.x * 100}%`,
    top: `${node.y * 100}%`,
    "--wash": cssColor(wash),
  }
}

function tileStyle(tile) {
  const w = Number(tile.w) || 0
  const h = Number(tile.h) || 0
  const x = Math.min(Number(tile.x) || 0, Math.max(0, 1 - w))
  const y = Math.min(Number(tile.y) || 0, Math.max(0, 1 - h))
  return {
    left: `${x * 100}%`,
    top: `${y * 100}%`,
    width: `${w * 100}%`,
  }
}
</script>

<template>
  <main v-if="map" ref="scroller" class="map-scroll">
    <img
      v-if="playMode"
      class="mode-badge map"
      :src="modeIcon"
      :alt="modeTitle"
    />
    <div class="board">
      <div ref="sheetEl" class="sheet" :style="boardStyle">
        <img
          v-for="tile in map.tiles"
          :key="tile.id"
          class="tile"
          :src="tile.image"
          :style="tileStyle(tile)"
          alt=""
        />
        <svg
          v-if="sheetSize.w && sheetSize.h"
          class="trail"
          :viewBox="trailViewBox"
          preserveAspectRatio="none"
        >
          <g v-for="(seg, index) in trailSegs" :key="index">
            <polyline
              :points="seg.points"
              :stroke="trailColor"
              :stroke-width="pathWidth"
            />
            <circle
              v-for="(dot, dotIndex) in seg.dots"
              :key="dotIndex"
              :cx="dot[0]"
              :cy="dot[1]"
              :r="pathWidth / 2"
            />
          </g>
        </svg>
        <button
          v-for="node in map.nodes"
          :key="node.id"
          class="node"
          :class="{ invite: node.invite, locked: !node.playable, done: node.done }"
          type="button"
          :style="nodeStyle(node)"
          :disabled="!node.launch"
          :aria-label="node.text"
          @click="emit('open', node)"
        >
          <img class="icon" :src="node.icon" alt="" />
          <img
            v-if="node.done"
            class="mark"
            src="/assets/images/ui/yes.svg"
            alt=""
          />
          <img
            v-if="!node.playable"
            class="lock"
            src="/assets/images/ui/lock.svg"
            alt=""
          />
        </button>
      </div>
    </div>
  </main>
</template>
