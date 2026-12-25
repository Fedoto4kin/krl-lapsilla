<script setup>
import { computed, onMounted, ref } from "vue"

import { cssColor, getMenu, putPlayMode, resetProgress } from "../api"

const emit = defineEmits(["open", "mode"])
const themes = ref([])
const mode = ref(null)
const restarting = ref(false)
const switching = ref(false)

const PRINTS_PER_THEME = 8

const modes = [
  {
    id: "journey",
    title: "Путешествие",
    icon: "/assets/images/ui/mode_journey.png",
    ink: "rgba(31, 133, 122, 1)",
  },
  {
    id: "overview",
    title: "Открытая карта",
    icon: "/assets/images/ui/mode_overview.png",
    ink: "rgba(51, 107, 199, 1)",
  },
]

function trailSeed(text) {
  let hash = 2166136261
  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return hash >>> 0
}

function trailUnit(seed) {
  let next = seed + 0x6d2b79f5
  next = Math.imul(next ^ (next >>> 15), next | 1)
  next ^= next + Math.imul(next ^ (next >>> 7), next | 61)
  return ((next ^ (next >>> 14)) >>> 0) / 4294967296
}

function filledPrints(theme) {
  const total = Number(theme.node_count) || 0
  const done = Number(theme.done_count) || 0
  if (!total || done <= 0) {
    return 0
  }
  if (theme.done || done >= total) {
    return PRINTS_PER_THEME
  }
  return Math.max(1, Math.round((done / total) * PRINTS_PER_THEME))
}

const trailGroups = computed(() =>
  themes.value.map((theme, themeIndex) => {
    const filled = filledPrints(theme)
    return {
      map_id: theme.map_id,
      prints: Array.from({ length: PRINTS_PER_THEME }, (_, index) => {
        const step = themeIndex * PRINTS_PER_THEME + index
        const left = step % 2 === 0
        const seed = trailSeed(`${theme.map_id}:${index}`)
        const drift = trailUnit(seed)
        const rise = trailUnit(seed + 17)
        const tilt = trailUnit(seed + 31)
        const scale = trailUnit(seed + 47)
        const gait = left ? -0.52 : 0.52
        return {
          key: `${theme.map_id}-${index}`,
          left,
          done: index < filled,
          style: {
            "--along": `${(drift - 0.5) * 0.86}rem`,
            "--across": `${gait + (rise - 0.5) * 0.42}rem`,
            "--tilt": `${(tilt - 0.5) * 24}deg`,
            "--scale": String(0.9 + scale * 0.16),
          },
        }
      }),
    }
  }),
)

async function loadMenu() {
  const menu = await getMenu()
  themes.value = menu.themes
  mode.value = menu.mode
}

onMounted(loadMenu)

function ink(theme) {
  return cssColor(theme.ink)
}

function open(theme) {
  if (theme.locked) {
    return
  }
  emit("open", theme.map_id)
}

async function chooseMode(next) {
  if (switching.value || !mode.value || next === mode.value) {
    return
  }
  switching.value = true
  try {
    const saved = await putPlayMode(next)
    emit("mode", saved.mode)
    await loadMenu()
  } finally {
    switching.value = false
  }
}

async function restart() {
  if (restarting.value) {
    return
  }
  restarting.value = true
  try {
    await resetProgress()
    await loadMenu()
  } finally {
    restarting.value = false
  }
}
</script>

<template>
  <main class="menu menu-home">
    <div v-if="mode" class="menu-tools">
      <!-- Temporary until the parental section (BACKLOG 2.7). -->
      <div class="mode-picks">
        <button
          v-for="item in modes"
          :key="item.id"
          class="mode-pick"
          type="button"
          :class="{ active: mode === item.id }"
          :style="{ '--ink': item.ink }"
          :disabled="switching"
          :aria-pressed="mode === item.id"
          :aria-label="item.title"
          @click="chooseMode(item.id)"
        >
          <img :src="item.icon" alt="" />
        </button>
      </div>
      <button
        class="restart"
        type="button"
        :disabled="restarting"
        @click="restart"
      >
        <img
          class="restart-icon"
          src="/assets/images/ui/reset_progress.png"
          alt=""
        />
        Начать заново
      </button>
    </div>
    <div class="menu-board">
      <div
        v-if="mode === 'journey'"
        class="theme-trail"
        aria-hidden="true"
      >
        <div
          v-for="group in trailGroups"
          :key="group.map_id"
          class="step"
        >
          <span
            v-for="print in group.prints"
            :key="print.key"
            class="paw"
            :class="{ done: print.done }"
            :style="print.style"
          >
            <img
              :src="
                print.left
                  ? '/assets/images/ui/theme_trail_paw.png'
                  : '/assets/images/ui/theme_trail_paw_mirror.png'
              "
              alt=""
            />
          </span>
        </div>
      </div>
      <div class="theme-row">
        <button
          v-for="theme in themes"
          :key="theme.map_id"
          class="theme"
          type="button"
          :class="{ locked: theme.locked }"
          :disabled="theme.locked"
          :style="{ '--ink': ink(theme) }"
          @click="open(theme)"
        >
          <img
            v-if="theme.done && !theme.locked"
            class="yes"
            src="/assets/images/ui/yes.svg"
            alt=""
          />
          <img
            v-if="theme.locked"
            class="lock"
            src="/assets/images/ui/lock.svg"
            alt=""
          />
          <span class="icons">
            <img class="big" :src="theme.icon_big" alt="" />
            <img class="small" :src="theme.icon_small" alt="" />
          </span>
          <span class="titles">
            <span class="krl">{{ theme.title }}</span>
            <span class="ru">{{ theme.subtitle }}</span>
          </span>
        </button>
      </div>
    </div>
  </main>
</template>
