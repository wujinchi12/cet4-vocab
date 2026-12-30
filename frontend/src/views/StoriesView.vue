<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { stories } from '../data/stories'
import { getWords, updateProgress } from '../api'
import { useSpeech } from '../composables/useSpeech'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const { speak, speaking, cancel } = useSpeech()

const activeId = ref(stories[0].id)
const activeStory = computed(() => stories.find((s) => s.id === activeId.value) || stories[0])
const selectedKey = ref(activeStory.value.words[0].word)
const selectedWord = computed(() => activeStory.value.words.find((w) => w.word === selectedKey.value) || activeStory.value.words[0])

const enriched = ref({})
const marked = ref({})
const marking = ref(false)
const markMessage = ref('')
const detailRef = ref(null)

/* Module-level cache: word lookup results survive route changes. */
const wordCache = new Map()

function escapeRegExp(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/* Split story text into plain text and clickable target words. */
const segments = computed(() => {
  const story = activeStory.value
  const pattern = story.words
    .map((w) => w.word)
    .sort((a, b) => b.length - a.length)
    .map(escapeRegExp)
    .join('|')
  const re = new RegExp(`\\b(${pattern})\\b`, 'gi')
  const parts = []
  let last = 0
  let match
  while ((match = re.exec(story.text)) !== null) {
    if (match.index > last) parts.push({ type: 'text', value: story.text.slice(last, match.index) })
    parts.push({ type: 'word', value: match[0], key: match[0].toLowerCase() })
    last = match.index + match[0].length
  }
  if (last < story.text.length) parts.push({ type: 'text', value: story.text.slice(last) })
  return parts
})

function usPhonetic(raw) {
  if (!raw) return ''
  const us = raw.match(/美\s*(\[[^\]]+\])/)
  if (us) return us[1]
  const uk = raw.match(/英\s*(\[[^\]]+\])/)
  return uk ? uk[1] : raw
}

const selectedPhonetic = computed(() => {
  const hit = enriched.value[selectedWord.value.word]
  const live = hit && hit.phonetic ? usPhonetic(hit.phonetic) : ''
  return live || selectedWord.value.phonetic || ''
})

async function lookup(word, level) {
  const key = `${level}:${word.toLowerCase()}`
  if (wordCache.has(key)) return wordCache.get(key)
  let hit = null
  const attempts = [{ search: word, level, size: 20 }, { search: word, size: 20 }]
  for (const params of attempts) {
    try {
      const { data } = await getWords(params)
      const items = Array.isArray(data?.items) ? data.items : []
      hit = items.find((it) => (it.english || '').toLowerCase() === word.toLowerCase()) || null
      if (hit) break
    } catch {
      /* try next attempt; offline fallback uses bundled data */
    }
  }
  wordCache.set(key, hit)
  return hit
}

async function enrichStory(story) {
  const pairs = await Promise.all(story.words.map(async (w) => [w.word, await lookup(w.word, story.level)]))
  const next = { ...enriched.value }
  for (const [word, hit] of pairs) {
    if (hit) next[word] = hit
  }
  enriched.value = next
}

function selectStory(id) {
  if (id === activeId.value) return
  cancel()
  activeId.value = id
  selectedKey.value = activeStory.value.words[0].word
  markMessage.value = ''
}

function pickWord(key) {
  selectedKey.value = key
}

function pickInlineWord(key) {
  selectedKey.value = key
  if (typeof window !== 'undefined' && window.innerWidth <= 960) {
    nextTick(() => {
      detailRef.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    })
  }
}

function speakSelected() {
  speak(selectedWord.value.word, 'en-US', 0.9)
}

async function markKnown() {
  const w = selectedWord.value
  if (marked.value[w.word] || marking.value) return
  if (!auth.isLoggedIn) {
    markMessage.value = '登录后即可把「我记住了」记录到学习进度。'
    return
  }
  const hit = enriched.value[w.word]
  if (!hit || !hit.id) {
    markMessage.value = '暂时无法连接词库，请稍后再试。'
    return
  }
  marking.value = true
  markMessage.value = ''
  try {
    await updateProgress(hit.id, true)
    marked.value = { ...marked.value, [w.word]: true }
    markMessage.value = '已记录到学习进度，间隔重复会安排下一次复习。'
  } catch {
    markMessage.value = '记录失败，请稍后重试。'
  } finally {
    marking.value = false
  }
}

watch(selectedKey, () => { markMessage.value = '' })

watch(activeId, () => {
  enrichStory(activeStory.value)
})

onMounted(() => {
  enrichStory(activeStory.value)
})

onBeforeUnmount(() => {
  cancel()
})
</script>

<template>
  <div class="stories-page">
    <header class="page-head">
      <p class="page-kicker mono">STORY VOCABULARY</p>
      <h2>故事记词</h2>
      <p class="page-lede">
        把单词放进情节里。先通读一遍故事，猜猜画线词的意思，再点开它，看看词根与联想。
      </p>
    </header>

    <div class="story-picker" role="tablist" aria-label="选择故事">
      <button
        v-for="story in stories"
        :key="story.id"
        type="button"
        role="tab"
        class="story-tab"
        :class="{ active: story.id === activeId }"
        :aria-selected="story.id === activeId"
        @click="selectStory(story.id)"
      >
        <span class="tab-no mono">{{ story.no }}</span>
        <span class="tab-title">{{ story.title }}</span>
        <span class="tab-meta mono">{{ story.levelLabel }} · {{ story.minutes }} 分钟</span>
      </button>
    </div>

    <div class="reader-grid">
      <article class="reader-card">
        <div class="reader-head">
          <p class="story-meta mono">{{ activeStory.levelLabel }} · 约 {{ activeStory.minutes }} 分钟 · {{ activeStory.words.length }} 个词</p>
          <h3>{{ activeStory.title }}</h3>
          <p class="story-subtitle">{{ activeStory.subtitle }}</p>
        </div>

        <p class="story-text">
          <template v-for="(seg, i) in segments" :key="i">
            <template v-if="seg.type === 'text'">{{ seg.value }}</template>
            <button
              v-else
              type="button"
              class="inline-word"
              :class="{ active: seg.key === selectedKey }"
              :aria-label="`查看 ${seg.value} 的释义与记忆方法`"
              @click="pickInlineWord(seg.key)"
            >{{ seg.value }}</button>
          </template>
        </p>

        <div class="reader-foot">
          <span class="foot-dot" aria-hidden="true"></span>
          画线词都可以点开。先猜，再看，记得更牢。
        </div>
      </article>

      <aside ref="detailRef" class="word-panel" aria-live="polite">
        <p class="panel-kicker mono">WORD CARD</p>

        <div class="panel-word-row">
          <h3 class="panel-word">{{ selectedWord.word }}</h3>
          <button
            type="button"
            class="speak-btn"
            :class="{ playing: speaking }"
            :aria-label="`朗读 ${selectedWord.word}`"
            :title="speaking ? '播放中…' : '听发音'"
            @click="speakSelected"
          >
            <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M4 9v6h4l5 4V5L8 9H4z" />
              <path d="M16.5 8.5a5 5 0 0 1 0 7" />
              <path d="M19 6a8.5 8.5 0 0 1 0 12" />
            </svg>
          </button>
        </div>

        <div class="panel-phonetic-row">
          <span class="phonetic mono">{{ selectedPhonetic }}</span>
          <span class="pos mono">{{ selectedWord.pos }}</span>
        </div>

        <p class="panel-meaning">{{ selectedWord.meaning }}</p>

        <div class="tip-box">
          <span class="method-chip" :class="selectedWord.method === '词根' || selectedWord.method === '组合词' ? 'root' : 'mnemonic'">{{ selectedWord.method }}</span>
          <p class="tip-text">{{ selectedWord.tip }}</p>
        </div>

        <div class="panel-action">
          <button
            type="button"
            class="know-btn"
            :class="{ done: marked[selectedWord.word] }"
            :disabled="marking || marked[selectedWord.word]"
            @click="markKnown"
          >{{ marked[selectedWord.word] ? '已记录 ✓' : (marking ? '记录中…' : '我记住了') }}</button>
          <p v-if="markMessage" class="mark-msg" :class="{ hint: !auth.isLoggedIn }">{{ markMessage }}</p>
        </div>

        <div class="panel-divider"></div>

        <p class="list-title mono">本故事词汇 · {{ activeStory.words.length }}</p>
        <div class="word-chips">
          <button
            v-for="w in activeStory.words"
            :key="w.word"
            type="button"
            class="word-chip"
            :class="{ active: w.word === selectedKey }"
            @click="pickWord(w.word)"
          >
            <span class="chip-word">{{ w.word }}</span>
            <span class="chip-meaning">{{ w.meaning }}</span>
          </button>
        </div>
      </aside>
    </div>

    <p class="page-note">
      小提示：词根拆解帮助你理解构词，谐音与画面联想只是记忆的拐杖。真正记住一个词，还要靠多听、多读、多用。
      <router-link to="/dictation" class="note-link">去听写里检验一下 →</router-link>
    </p>
  </div>
</template>

<style scoped>
.stories-page {
  max-width: 1120px;
  margin: 0 auto;
}

.page-head { margin-bottom: 28px; }
.page-kicker {
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.08em;
}
.page-head h2 {
  margin-bottom: 12px;
  font-size: clamp(32px, 4vw, 48px);
  font-weight: 600;
  letter-spacing: -0.035em;
}
.page-lede {
  max-width: 34em;
  color: var(--muted);
  font-size: 15.5px;
  line-height: 1.8;
}

/* ── Story picker ─────────────────────────────────── */
.story-picker {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 24px;
}
.story-tab {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  padding: 14px 14px 12px;
  text-align: left;
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 18px;
  color: var(--ink);
  transition: border-color 0.2s var(--ease-out), background-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}
.story-tab:hover { border-color: var(--faint); transform: translateY(-2px); background: var(--wash); }
.story-tab.active {
  background: var(--ink);
  border-color: var(--ink);
  color: #ffffff;
}
.tab-no { font-size: 10px; opacity: 0.55; letter-spacing: 0.06em; }
.tab-title { font-size: 14px; font-weight: 600; letter-spacing: -0.01em; white-space: nowrap; }
.tab-meta { font-size: 10px; opacity: 0.6; white-space: nowrap; }
.story-tab.active .tab-meta { opacity: 0.75; }

/* ── Reader grid ──────────────────────────────────── */
.reader-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.85fr);
  gap: 24px;
  align-items: start;
}

.reader-card {
  padding: clamp(24px, 3.4vw, 44px);
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 28px;
  box-shadow: var(--shadow-soft);
}
.reader-head { margin-bottom: 22px; }
.story-meta {
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.05em;
}
.reader-head h3 {
  margin-bottom: 8px;
  font-size: clamp(28px, 3vw, 38px);
  font-weight: 600;
  letter-spacing: -0.03em;
}
.story-subtitle { color: var(--muted); font-size: 14.5px; }

.story-text {
  color: var(--ink-soft);
  font-size: 17.5px;
  line-height: 2.05;
  white-space: pre-line;
  letter-spacing: 0.005em;
}
.inline-word {
  display: inline;
  padding: 1px 4px;
  margin: 0 1px;
  border: none;
  border-radius: 6px;
  background: rgba(0, 157, 255, 0.09);
  color: var(--accent-ink);
  font-family: var(--font-sans);
  font-size: inherit;
  font-weight: 600;
  line-height: inherit;
  letter-spacing: -0.005em;
  box-shadow: inset 0 -1.5px 0 rgba(0, 102, 204, 0.35);
  transition: background-color 0.18s var(--ease-out), color 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out);
}
.inline-word:hover {
  background: rgba(0, 157, 255, 0.16);
  color: var(--ink);
  transform: none;
}
.inline-word.active {
  background: var(--sun);
  color: var(--ink);
  box-shadow: inset 0 -1.5px 0 rgba(22, 22, 21, 0.25);
}

.reader-foot {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 28px;
  padding-top: 18px;
  border-top: 1px solid var(--rule);
  color: var(--muted);
  font-size: 12.5px;
}
.foot-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--glass); flex-shrink: 0; }

/* ── Word panel ───────────────────────────────────── */
.word-panel {
  position: sticky;
  top: 86px;
  padding: 24px;
  background: var(--wash);
  border: 1px solid var(--rule);
  border-radius: 28px;
}
.panel-kicker {
  margin-bottom: 16px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.08em;
}
.panel-word-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.panel-word {
  min-width: 0;
  font-size: clamp(30px, 3.4vw, 42px);
  font-weight: 600;
  line-height: 1.05;
  letter-spacing: -0.04em;
  overflow-wrap: anywhere;
}
.speak-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid var(--rule);
  background: var(--canvas);
  color: var(--ink);
  transition: background-color 0.2s var(--ease-out), color 0.2s var(--ease-out), border-color 0.2s var(--ease-out);
}
.speak-btn:hover { background: var(--ink); color: #ffffff; border-color: var(--ink); transform: none; }
.speak-btn.playing { background: var(--glass); color: #ffffff; border-color: var(--glass); }

.panel-phonetic-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-top: 10px;
}
.phonetic { color: var(--muted); font-size: 13px; }
.pos {
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--canvas);
  border: 1px solid var(--rule);
  color: var(--muted);
  font-size: 10.5px;
  white-space: nowrap;
}

.panel-meaning {
  margin: 16px 0 18px;
  color: var(--ink);
  font-size: 21px;
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: -0.015em;
  overflow-wrap: anywhere;
}

.tip-box {
  padding: 16px;
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 16px;
}
.method-chip {
  display: inline-block;
  margin-bottom: 9px;
  padding: 3px 9px;
  border-radius: var(--radius-pill);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
}
.method-chip.root { background: var(--tint-green); color: #145c40; }
.method-chip.mnemonic { background: var(--sun); color: var(--ink); }
.tip-text {
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.85;
}

.panel-action { margin-top: 18px; }
.know-btn {
  width: 100%;
  padding: 11px 16px;
  border-radius: var(--radius-pill);
  background: var(--ink);
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
}
.know-btn:hover { background: var(--ink-soft); }
.know-btn.done,
.know-btn:disabled {
  background: var(--chip);
  color: var(--muted);
  box-shadow: none;
}
.mark-msg {
  margin-top: 9px;
  color: var(--success);
  font-size: 12.5px;
  line-height: 1.6;
}
.mark-msg.hint { color: var(--muted); }

.panel-divider {
  height: 1px;
  margin: 20px 0 16px;
  background: var(--rule);
}
.list-title {
  margin-bottom: 10px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.06em;
}
.word-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.word-chip {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  max-width: 100%;
  padding: 6px 11px;
  border-radius: 12px;
  border: 1px solid transparent;
  background: var(--canvas);
  color: var(--ink);
  font-size: 12.5px;
  transition: border-color 0.18s var(--ease-out), background-color 0.18s var(--ease-out);
}
.word-chip:hover { border-color: var(--faint); transform: none; }
.word-chip.active { border-color: var(--ink); background: var(--canvas); }
.chip-word { font-weight: 600; font-family: var(--font-mono); font-size: 12px; }
.chip-meaning { color: var(--muted); font-size: 11.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 130px; }

.page-note {
  max-width: 760px;
  margin: 28px auto 0;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.8;
  text-align: center;
}
.note-link { margin-left: 6px; color: var(--accent-ink); font-weight: 500; white-space: nowrap; }
.note-link:hover { color: var(--ink); }

/* ── Responsive ───────────────────────────────────── */
@media (max-width: 1024px) {
  .story-picker { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 960px) {
  .reader-grid { grid-template-columns: minmax(0, 1fr); }
  .word-panel { position: static; }
}

@media (max-width: 640px) {
  .page-head h2 { font-size: 34px; }
  .page-lede { font-size: 15px; }
  .story-picker { gap: 8px; }
  .story-tab { padding: 11px 11px 10px; border-radius: 15px; }
  .tab-title { font-size: 13px; }
  .tab-meta { font-size: 9.5px; }
  .reader-card { padding: 24px 20px; border-radius: 24px; }
  .story-text { font-size: 16.5px; line-height: 2; }
  .word-panel { padding: 20px; border-radius: 24px; }
  .panel-word { font-size: 34px; }
  .panel-meaning { font-size: 19px; }
}

@media (max-width: 380px) {
  .story-picker { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (prefers-reduced-motion: reduce) {
  .story-tab:hover { transform: none; }
}
</style>
