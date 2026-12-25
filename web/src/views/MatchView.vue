<script setup>
const props = defineProps({
  round: { type: Object, default: null },
  feedback: { type: Object, default: null },
  locked: { type: Boolean, default: false },
  subjectEnlarged: { type: Boolean, default: false },
})
const emit = defineEmits(["choose", "hear"])

function face(option) {
  if (props.feedback && props.feedback.optionId === option.id && props.feedback.flip) {
    return props.feedback.flip
  }
  return option
}

function marked(option) {
  return props.feedback && props.feedback.optionId === option.id && props.feedback.ok !== null
}

function enlarged(option) {
  return props.feedback && props.feedback.optionId === option.id && props.feedback.enlarged
}
</script>

<template>
  <main v-if="round" class="match">
    <figure class="subject" @click="emit('hear')">
      <img
        :class="{ enlarged: subjectEnlarged }"
        :src="round.subject.image"
        alt=""
      />
      <figcaption>{{ round.subject.krl }}</figcaption>
    </figure>
    <div class="options">
      <button
        v-for="option in round.options"
        :key="option.id"
        class="option"
        type="button"
        :disabled="locked"
        @click="emit('choose', option)"
      >
        <img
          v-if="marked(option) && feedback.ok"
          class="stamp"
          src="/assets/images/ui/yes.svg"
          alt=""
        />
        <img
          v-if="marked(option) && feedback.ok === false"
          class="stamp"
          src="/assets/images/ui/no.svg"
          alt=""
        />
        <img
          class="art"
          :class="{ enlarged: enlarged(option) }"
          :src="face(option).image"
          alt=""
        />
        <span>{{ face(option).krl }}</span>
      </button>
    </div>
  </main>
</template>
