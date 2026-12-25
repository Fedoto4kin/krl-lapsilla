<script setup>
import { onMounted, ref } from "vue"

import { cssColor, getMenu } from "../api"

const emit = defineEmits(["open"])
const themes = ref([])

onMounted(async () => {
  const menu = await getMenu()
  themes.value = menu.themes
})

function ink(theme) {
  return cssColor(theme.ink)
}
</script>

<template>
  <main class="menu">
    <button
      v-for="theme in themes"
      :key="theme.map_id"
      class="theme"
      type="button"
      :style="{ '--ink': ink(theme) }"
      @click="emit('open', theme.map_id)"
    >
      <img
        v-if="theme.done"
        class="yes"
        src="/assets/images/ui/yes.svg"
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
