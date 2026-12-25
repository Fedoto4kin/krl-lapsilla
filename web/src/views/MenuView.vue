<script setup>
import { computed, onMounted, ref } from "vue"

import { cssColor, getMenu, putPlayMode, resetProgress } from "../api"

const emit = defineEmits(["open", "mode"])
const themes = ref([])
const mode = ref(null)
const restarting = ref(false)
const switching = ref(false)

const journey = computed(() => mode.value === "journey")
const nextMode = computed(() =>
  mode.value === "overview" ? "journey" : "overview",
)
const switchLabel = computed(() =>
  nextMode.value === "overview" ? "Открытая карта" : "Путешествие",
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

async function toggleMode() {
  if (switching.value || !mode.value) {
    return
  }
  switching.value = true
  try {
    const saved = await putPlayMode(nextMode.value)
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
  <main class="menu">
    <div v-if="mode" class="menu-tools">
      <!-- Temporary until the parental section (BACKLOG 2.7). -->
      <button
        class="mode-switch"
        type="button"
        :disabled="switching"
        @click="toggleMode"
      >
        {{ switchLabel }}
      </button>
      <button
        v-if="journey"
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
  </main>
</template>
