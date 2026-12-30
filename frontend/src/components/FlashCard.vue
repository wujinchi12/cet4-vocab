<script setup>
import { ref, watch } from 'vue'
import { useSpeech } from '../composables/useSpeech'

const props = defineProps({ word: Object })
const flipped = ref(false)
const { speak, speaking } = useSpeech()

watch(() => props.word?.word_id, () => { flipped.value = false })

function flip() { flipped.value = !flipped.value }
</script>

<template>
  <div class="flashcard" :class="{ flipped }" @click="flip">
    <div class="card-inner">
      <div class="card-front">
        <button
          class="speak-btn"
          :class="{ playing: speaking }"
          @click.stop="speak(word?.english)"
          title="发音"
        >&#9654;</button>
        <span class="word-text">{{ word?.english }}</span>
        <span v-if="word?.phonetic" class="phonetic">{{ word.phonetic }}</span>
        <span class="hint">点击翻转</span>
      </div>
      <div class="card-back">
        <button
          class="speak-btn"
          :class="{ playing: speaking }"
          @click.stop="speak(word?.english)"
          title="发音"
        >&#9654;</button>
        <span class="word-text chinese">{{ word?.chinese }}</span>
        <span class="hint">{{ word?.english }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.flashcard {
  width: 100%;
  max-width: 560px;
  height: 320px;
  margin: 24px auto 0;
  perspective: 800px;
  cursor: pointer;
  user-select: none;
}
.card-inner {
  position: relative;
  width: 100%;
  height: 100%;
  transition: transform 0.45s var(--ease-out);
  transform-style: preserve-3d;
}
.flipped .card-inner { transform: rotateY(180deg); }
.card-front, .card-back {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 28px;
  border: 1px solid var(--border);
  background: var(--card-bg);
  box-shadow: var(--shadow-soft);
  backface-visibility: hidden;
  padding: 28px;
  overflow-y: auto;
}
.card-back { transform: rotateY(180deg); background: var(--wash); }
.word-text { font-size: clamp(30px, 4vw, 44px); font-weight: 600; letter-spacing: -0.04em; line-height: 1.1; }
.word-text.chinese {
  font-size: clamp(22px, 2.6vw, 30px);
  line-height: 1.45;
  letter-spacing: -0.02em;
  word-break: break-word;
  text-align: center;
}
.phonetic { font-size: 13px; color: var(--text-secondary); margin-top: 10px; }
.hint { margin-top: 20px; font-size: 12px; color: var(--text-secondary); }
.speak-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  padding: 0;
  margin-bottom: 14px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--wash);
  color: var(--muted);
  font-size: 11px;
}
.speak-btn:hover, .speak-btn.playing { background: var(--ink); color: #ffffff; border-color: var(--ink); transform: none; }

@media (max-width: 480px) {
  .flashcard { height: 260px; margin-top: 18px; }
  .word-text { font-size: 32px; }
  .word-text.chinese { font-size: 21px; }
}
</style>
