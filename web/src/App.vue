<script setup>
import { computed, onBeforeUnmount, ref, shallowRef, watch } from "vue"

import {
  AUTO_LEAVE_MS,
  answerMatch,
  getMap,
  getPlayMode,
  playList,
  putPlayMode,
  startDrag,
  startExplore,
  startFinish,
  startMatch,
  stopAudio,
  wait,
} from "./api"
import DragView from "./views/DragView.vue"
import ExploreView from "./views/ExploreView.vue"
import FinishView from "./views/FinishView.vue"
import IntroView from "./views/IntroView.vue"
import MapView from "./views/MapView.vue"
import MatchView from "./views/MatchView.vue"
import MenuView from "./views/MenuView.vue"
import ModeView from "./views/ModeView.vue"

const screen = ref("intro")
const playMode = ref(null)
const fading = ref(false)
const mapId = ref("")
const themeDone = ref(false)
const round = shallowRef(null)
const cards = ref([])
const finished = ref(false)
const busy = ref(false)
const feedback = ref(null)
const error = ref("")
const pendingRound = shallowRef(null)
const subjectEnlarged = ref(false)
let leaveTimer = null
let announceSeq = 0

const showBack = computed(() => {
  if (screen.value === "menu" || screen.value === "intro") {
    return false
  }
  if (screen.value === "mode") {
    return Boolean(playMode.value)
  }
  return true
})
const pulseBack = computed(() => screen.value === "map" && themeDone.value)
const inGame = computed(() =>
  ["explore", "match", "drag", "finish"].includes(screen.value),
)

function clearLeave() {
  if (leaveTimer) {
    clearTimeout(leaveTimer)
    leaveTimer = null
  }
}

function cancelAnnounce() {
  announceSeq += 1
  subjectEnlarged.value = false
}

async function announceSubject(nextRound) {
  const seq = ++announceSeq
  subjectEnlarged.value = false
  await wait(80)
  if (seq !== announceSeq || screen.value !== "match") {
    return
  }
  subjectEnlarged.value = true
  const clip = nextRound && nextRound.subject && nextRound.subject.audio
  if (clip) {
    await playList([clip])
  } else {
    await wait(450)
  }
  if (seq !== announceSeq || screen.value !== "match") {
    return
  }
  subjectEnlarged.value = false
  await wait(280)
}

async function hearSubject() {
  if (busy.value || finished.value || screen.value !== "match") {
    return
  }
  const clip = round.value && round.value.subject && round.value.subject.audio
  if (!clip) {
    return
  }
  await playList([clip])
}

function offerLeave() {
  finished.value = true
  clearLeave()
  leaveTimer = setTimeout(() => {
    leaveGame()
  }, AUTO_LEAVE_MS)
}

onBeforeUnmount(() => {
  clearLeave()
  stopAudio()
})

watch(finished, (value) => {
  if (!value) {
    clearLeave()
  }
})

async function enterMenu() {
  if (fading.value) {
    return
  }
  fading.value = true
  try {
    const saved = await getPlayMode()
    playMode.value = saved.mode || null
  } catch {
    playMode.value = null
  }
  window.setTimeout(() => {
    screen.value = playMode.value ? "menu" : "mode"
    fading.value = false
  }, 450)
}

async function chooseMode(mode) {
  const saved = await putPlayMode(mode)
  playMode.value = saved.mode
  screen.value = "menu"
}

function onModeChange(mode) {
  playMode.value = mode
}

function goMenu() {
  clearLeave()
  cancelAnnounce()
  stopAudio()
  screen.value = "menu"
  error.value = ""
  feedback.value = null
  finished.value = false
  pendingRound.value = null
}

async function openMap(id) {
  mapId.value = id
  error.value = ""
  const map = await getMap(id)
  themeDone.value = map.theme_done
  screen.value = "map"
}

async function openNode(node) {
  error.value = ""
  finished.value = false
  feedback.value = null
  pendingRound.value = null
  clearLeave()
  cancelAnnounce()
  stopAudio()
  const body = {
    config: node.config,
    map_id: mapId.value,
    node_id: node.id,
  }
  try {
    if (node.action === "explore") {
      const started = await startExplore({
        map_id: mapId.value,
        node_id: node.id,
      })
      cards.value = started.cards
      screen.value = "explore"
      return
    }
    if (node.action === "match") {
      const started = await startMatch(body)
      round.value = started.round
      screen.value = "match"
      busy.value = true
      try {
        await announceSubject(started.round)
      } finally {
        busy.value = false
      }
      return
    }
    if (node.action === "drag_feed") {
      const started = await startDrag(body)
      round.value = started.round
      screen.value = "drag"
      return
    }
    if (node.action === "pair_review") {
      const started = await startFinish(body)
      round.value = started.round
      screen.value = "finish"
    }
  } catch (err) {
    error.value = err.message
  }
}

async function choose(option) {
  if (busy.value || finished.value) {
    return
  }
  busy.value = true
  feedback.value = { optionId: option.id, ok: null, enlarged: false, flip: null }
  try {
    const result = await answerMatch(option.id)
    feedback.value = {
      optionId: option.id,
      ok: result.ok,
      enlarged: false,
      flip: null,
    }
    if (result.ok) {
      await wait(40)
      feedback.value = { ...feedback.value, enlarged: true }
      await wait(420)
      await playList(result.audio)
      if (result.finished) {
        offerLeave()
        return
      }
      round.value = result.round
      feedback.value = null
      await announceSubject(result.round)
      return
    }
    await playList(result.audio)
    feedback.value = { ...feedback.value, flip: result.flip }
    await wait(900)
    feedback.value = null
  } catch (err) {
    error.value = err.message
    feedback.value = null
  } finally {
    busy.value = false
  }
}

function onExploreDone() {
  offerLeave()
}

function onRound(next) {
  round.value = next
}

function onMemoryPage(next) {
  pendingRound.value = next
  finished.value = true
  clearLeave()
  leaveTimer = setTimeout(() => {
    onNext()
  }, AUTO_LEAVE_MS)
}

function onGameDone() {
  offerLeave()
}

function onGameError(message) {
  error.value = message
}

async function leaveGame() {
  clearLeave()
  cancelAnnounce()
  stopAudio()
  busy.value = false
  finished.value = false
  feedback.value = null
  round.value = null
  cards.value = []
  pendingRound.value = null
  await openMap(mapId.value)
}

function onNext() {
  if (pendingRound.value) {
    round.value = pendingRound.value
    pendingRound.value = null
    finished.value = false
    return
  }
  leaveGame()
}

function onBack() {
  if (inGame.value) {
    leaveGame()
    return
  }
  if (screen.value === "mode") {
    screen.value = "menu"
    return
  }
  goMenu()
}
</script>

<template>
  <div class="shell" :class="{ map: screen === 'map', game: inGame }">
    <button
      v-if="showBack"
      class="nav back"
      type="button"
      aria-label="Назад"
      @click="onBack"
    >
      <img
        class="wash"
        :class="{ pulse: pulseBack }"
        src="/assets/images/ui/back_wash.png"
        alt=""
      />
      <img class="arrow" src="/assets/images/ui/back_arrow.png" alt="" />
    </button>
    <button
      v-if="finished"
      class="nav next"
      type="button"
      aria-label="Дальше"
      @click="onNext"
    >
      <img class="wash pulse" src="/assets/images/ui/next_wash.png" alt="" />
      <img class="arrow" src="/assets/images/ui/next_arrow.png" alt="" />
    </button>
    <p v-if="error" class="banner">{{ error }}</p>
    <IntroView v-if="screen === 'intro'" :fading="fading" @enter="enterMenu" />
    <ModeView v-else-if="screen === 'mode'" @pick="chooseMode" />
    <MenuView
      v-else-if="screen === 'menu'"
      @open="openMap"
      @mode="onModeChange"
    />
    <MapView
      v-else-if="screen === 'map'"
      :map-id="mapId"
      :play-mode="playMode"
      @open="openNode"
    />
    <ExploreView
      v-else-if="screen === 'explore'"
      :cards="cards"
      :locked="finished"
      @done="onExploreDone"
      @error="onGameError"
    />
    <MatchView
      v-else-if="screen === 'match'"
      :round="round"
      :feedback="feedback"
      :locked="busy || finished"
      :subject-enlarged="subjectEnlarged"
      @choose="choose"
      @hear="hearSubject"
    />
    <DragView
      v-else-if="screen === 'drag'"
      :round="round"
      @round="onRound"
      @done="onGameDone"
      @error="onGameError"
    />
    <FinishView
      v-else-if="screen === 'finish'"
      :round="round"
      @round="onRound"
      @page="onMemoryPage"
      @done="onGameDone"
      @error="onGameError"
    />
  </div>
</template>
