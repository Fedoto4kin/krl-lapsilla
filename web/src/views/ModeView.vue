<script setup>
const emit = defineEmits(["pick"])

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
</script>

<template>
  <main class="menu menu-mode">
    <button
      v-for="mode in modes"
      :key="mode.id"
      class="theme"
      type="button"
      :style="{ '--ink': mode.ink }"
      @click="emit('pick', mode.id)"
    >
      <span class="icons">
        <img class="big" :src="mode.icon" alt="" />
      </span>
      <span class="titles">
        <span class="krl">{{ mode.title }}</span>
      </span>
    </button>
  </main>
</template>
