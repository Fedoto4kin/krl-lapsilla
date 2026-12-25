<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue"

import { startIntroMotion } from "../introMotion"

defineProps({
  fading: { type: Boolean, default: false },
})
const emit = defineEmits(["enter"])

const root = ref(null)
const ground = {}
const sun = ref(null)
const moon = ref(null)
const bird = ref(null)
const birdMirror = ref(null)
let stop = null

const tiles = [
  ["tracks_mirror", "/assets/images/common/map_tiles/tracks_mirror.png"],
  ["pines_pair", "/assets/images/common/map_tiles/pines_pair.png"],
  ["pines_hill", "/assets/images/common/map_tiles/pines_hill.png"],
  ["deer", "/assets/images/common/map_tiles/deer.png"],
  ["deer_mirror", "/assets/images/common/map_tiles/deer_mirror.png"],
  ["tracks", "/assets/images/common/map_tiles/tracks.png"],
  ["hill_water", "/assets/images/common/map_tiles/hill_water.png"],
  ["fish_mirror", "/assets/images/common/map_tiles/fish_mirror.png"],
]

function setGround(id) {
  return (el) => {
    if (el) {
      ground[id] = el
    }
  }
}

onMounted(() => {
  stop = startIntroMotion({
    root: root.value,
    ground,
    sun: sun.value,
    moon: moon.value,
    bird: bird.value,
    birdMirror: birdMirror.value,
  })
})

onBeforeUnmount(() => {
  if (stop) {
    stop()
  }
})
</script>

<template>
  <button
    ref="root"
    class="intro"
    :class="{ fading }"
    type="button"
    @click="emit('enter')"
  >
    <img
      v-for="[id, src] in tiles"
      :key="id"
      :ref="setGround(id)"
      class="motif"
      :src="src"
      alt=""
    />
    <img
      ref="sun"
      class="motif sky"
      src="/assets/images/common/map_tiles/sun.png"
      alt=""
    />
    <img ref="moon" class="motif sky" src="/assets/images/ui/intro_moon.png" alt="" />
    <img
      ref="bird"
      class="motif sky"
      src="/assets/images/common/map_tiles/bird.png"
      alt=""
    />
    <img
      ref="birdMirror"
      class="motif sky"
      src="/assets/images/common/map_tiles/bird_mirror.png"
      alt=""
    />
    <span class="hero">
      <img
        class="title"
        src="/assets/images/ui/intro_title.png"
        alt="Karielan keildä lapšilla"
      />
      <span class="subtitle">Карельский язык — детям</span>
      <span class="pulse" aria-hidden="true">
        <span class="ring"></span>
        <span class="ring late"></span>
        <span class="core"></span>
      </span>
      <span class="cta">Нажмите, чтобы начать</span>
    </span>
  </button>
</template>
