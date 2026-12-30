<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { getExamPapers, getWords } from '../api'
import { useAuthStore } from '../stores/auth'
import { useLevel } from '../composables/useLevel'

const auth = useAuthStore()
const { level } = useLevel()

/* Real CET entries, used only when the public word API is unreachable. */
const FALLBACK_WORDS = {
  cet4: [
    { id: 'fallback-c4-1', english: 'vivid', chinese: '生动的', phonetic: "英 ['vɪvɪd] 美 ['vɪvɪd]" },
    { id: 'fallback-c4-2', english: 'fundamental', chinese: '基本的', phonetic: "英 [ˌfʌndə'mentl] 美 [ˌfʌndə'mentl]" },
    { id: 'fallback-c4-3', english: 'emphasize', chinese: '强调', phonetic: "英 ['emfəsaɪz] 美 ['emfəsaɪz]" },
    { id: 'fallback-c4-4', english: 'corridor', chinese: '走廊', phonetic: "英 ['kɒrɪdɔː(r)] 美 ['kɔːrɪdɔːr]" },
    { id: 'fallback-c4-5', english: 'moist', chinese: '湿润的', phonetic: "英 [mɔɪst] 美 [mɔɪst]" },
    { id: 'fallback-c4-6', english: 'capture', chinese: '抓取', phonetic: "英 ['kæptʃə(r)] 美 ['kæptʃər]" },
  ],
  cet6: [
    { id: 'fallback-c6-1', english: 'abbreviation', chinese: '缩写', phonetic: "英 [əˌbriːvi'eɪʃn] 美 [əˌbriːvi'eɪʃn]" },
    { id: 'fallback-c6-2', english: 'acknowledge', chinese: '承认；告知收到；公认；表示感谢；注意到', phonetic: "英 [ək'nɒlɪdʒ] 美 [ək'nɑːlɪdʒ]" },
    { id: 'fallback-c6-3', english: 'advocate', chinese: '提倡；主张；拥护者；提倡者', phonetic: "英 ['ædvəkeɪt] 美 ['ædvəkeɪt]" },
    { id: 'fallback-c6-4', english: 'notorious', chinese: '臭名昭著的', phonetic: "英 [nəʊ'tɔːriəs] 美 [noʊ'tɔːriəs]" },
  ],
}

const ROTATE_MS = 4800
const prefersReducedMotion = typeof window !== 'undefined'
  && typeof window.matchMedia === 'function'
  && window.matchMedia('(prefers-reduced-motion: reduce)').matches

const words = ref([])
const active = ref(0)
const loading = ref(true)
const paused = ref(false)
const stats = ref({ cet4: 4574, cet6: 1665, papers: 5 })
let rotateTimer = null

const current = computed(() => words.value[active.value] || null)

const currentPhonetic = computed(() => {
  const raw = current.value?.phonetic || ''
  if (!raw) return ''
  const us = raw.match(/美\s*(\[[^\]]+\])/)
  if (us) return us[1]
  const uk = raw.match(/英\s*(\[[^\]]+\])/)
  return uk ? uk[1] : raw
})

const counter = computed(() => {
  const total = String(words.value.length || 0).padStart(2, '0')
  return `${String(active.value + 1).padStart(2, '0')} / ${total}`
})

const steps = [
  {
    no: '01',
    title: '先认识',
    body: '用闪卡过一遍今天的词，或者读一则小故事，把词放进情节与画面里。不急着一次记住。',
    to: '/flashcard',
    action: '闪卡复习',
  },
  {
    no: '02',
    title: '再检验',
    body: '选择题、填空题、配对题轮换着来，再到听写里听发音、拼一遍，把“看着眼熟”变成“真的会”。',
    to: '/quiz',
    action: '开始测验',
  },
  {
    no: '03',
    title: '然后，再见一面',
    body: '做错的词自动进错题本，按间隔重复安排下一次复习，直到不再陌生。',
    to: '/wrong-answers',
    action: '打开错题本',
  },
]

const tools = [
  { no: '01', to: '/words', label: '词汇表', note: '浏览与搜索四级 / 六级全部词条' },
  { no: '02', to: '/flashcard', label: '闪卡', note: '翻面记忆，间隔重复安排复习' },
  { no: '03', to: '/dictation', label: '听写练习', note: '听发音拼写单词，拼错自动进错题本' },
  { no: '04', to: '/stories', label: '故事记词', note: '六则短故事，把四六级词汇放进情节与联想' },
  { no: '05', to: '/grammar', label: '语法训练', note: '636 道语法填空与选择题，按分类和单元刷' },
  { no: '06', to: '/quiz', label: '测验', note: '选择、填空、配对三种题型' },
  { no: '07', to: '/wrong-answers', label: '错题本', note: '做错的词留在这里，直到真正掌握' },
  { no: '08', to: '/favorites', label: '收藏库', note: '把想多看一眼的词收进来' },
  { no: '09', to: '/real-exams', label: '真题库', note: '历年真题与听力原文 PDF' },
  { no: '10', to: '/exam', label: '模拟测试', note: '限时模拟，提前适应考试节奏' },
  { no: '11', to: '/leaderboard', label: '排行榜', note: '看看大家的学习进度' },
]

function shuffle(list) {
  const arr = [...list]
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
  }
  return arr
}

function stopRotation() {
  if (rotateTimer) {
    clearInterval(rotateTimer)
    rotateTimer = null
  }
}

function startRotation() {
  stopRotation()
  if (prefersReducedMotion || words.value.length < 2) return
  rotateTimer = setInterval(() => {
    if (!paused.value) active.value = (active.value + 1) % words.value.length
  }, ROTATE_MS)
}

function selectWord(index) {
  active.value = index
  startRotation()
}

async function loadStats() {
  try {
    const [cet4, cet6, papers] = await Promise.all([
      getWords({ level: 'cet4', size: 1 }),
      getWords({ level: 'cet6', size: 1 }),
      getExamPapers(),
    ])
    if (typeof cet4.data?.total === 'number' && cet4.data.total > 0) stats.value.cet4 = cet4.data.total
    if (typeof cet6.data?.total === 'number' && cet6.data.total > 0) stats.value.cet6 = cet6.data.total
    if (Array.isArray(papers.data) && papers.data.length > 0) stats.value.papers = papers.data.length
  } catch {
    /* keep the last known real counts */
  }
}

async function loadWordBank() {
  loading.value = true
  stopRotation()
  try {
    const { data } = await getWords({ level: level.value, size: 50, page: 1 })
    const seen = new Set()
    const items = (Array.isArray(data?.items) ? data.items : [])
      .filter((w) => w && w.english && w.chinese)
      .filter((w) => {
        const key = String(w.english).toLowerCase()
        if (seen.has(key)) return false
        seen.add(key)
        return true
      })
    words.value = items.length ? shuffle(items).slice(0, 8) : FALLBACK_WORDS[level.value]
  } catch {
    words.value = FALLBACK_WORDS[level.value] || FALLBACK_WORDS.cet4
  } finally {
    active.value = 0
    loading.value = false
    startRotation()
  }
}

watch(level, () => {
  paused.value = false
  loadWordBank()
})

onMounted(() => {
  loadStats()
  loadWordBank()
})

onBeforeUnmount(stopRotation)
</script>

<template>
  <div class="home">
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-copy">
        <p class="kicker mono"><span class="kicker-dot" aria-hidden="true"></span> CET · 四六级词汇</p>
        <h1 id="hero-title">一个词，<br><span class="mark">一个词</span>地记住。</h1>
        <p class="lede">
          不追求一次背完。每天认识几个词，让闪卡、故事、听写、语法练习和间隔重复，陪你把它们留到最后。
        </p>
        <div class="hero-actions">
          <router-link :to="auth.isLoggedIn ? '/flashcard' : '/register'" class="cta-primary">
            {{ auth.isLoggedIn ? '继续背单词' : '开始学习' }}
            <span class="cta-arrow" aria-hidden="true">→</span>
          </router-link>
          <router-link to="/words" class="cta-quiet">先逛逛词汇表</router-link>
        </div>
        <dl class="facts" aria-label="词库规模">
          <div class="fact">
            <dt class="mono">四级词汇</dt>
            <dd>{{ stats.cet4.toLocaleString() }}</dd>
          </div>
          <div class="fact">
            <dt class="mono">六级词汇</dt>
            <dd>{{ stats.cet6.toLocaleString() }}</dd>
          </div>
          <div class="fact">
            <dt class="mono">模拟真题</dt>
            <dd>{{ stats.papers }}<span class="unit">套</span></dd>
          </div>
        </dl>
      </div>

      <div
        class="word-stage"
        :class="{ paused }"
        role="region"
        aria-label="单词展示"
        @mouseenter="paused = true"
        @mouseleave="paused = false"
        @focusin="paused = true"
        @focusout="paused = false"
      >
        <div class="stage-head">
          <span class="mono">WORD OF THE MOMENT</span>
          <span class="mono">{{ counter }}</span>
        </div>

        <div class="stage-body" aria-live="polite">
          <div v-if="current" :key="current.id || current.english" class="word-block word-enter">
            <span class="level-tag mono">{{ level === 'cet4' ? 'CET-4' : 'CET-6' }}</span>
            <h2 class="word">{{ current.english }}</h2>
            <p v-if="currentPhonetic" class="phonetic mono">{{ currentPhonetic }}</p>
            <p class="meaning">{{ current.chinese }}</p>
          </div>
          <div v-else class="word-block">
            <p class="stage-empty mono">{{ loading ? 'OPENING THE WORD BOOK…' : 'NO WORDS YET' }}</p>
          </div>
        </div>

        <div class="stage-foot">
          <div class="stage-dots" role="tablist" aria-label="切换展示的单词">
            <button
              v-for="(w, i) in words"
              :key="w.id || w.english"
              type="button"
              role="tab"
              class="dot"
              :class="{ active: i === active }"
              :aria-selected="i === active"
              :aria-label="`查看 ${w.english}`"
              @click="selectWord(i)"
            ></button>
          </div>
          <router-link to="/flashcard" class="stage-link">
            用闪卡复习 <span aria-hidden="true">↗</span>
          </router-link>
        </div>

        <div class="stage-progress" aria-hidden="true">
          <span :key="active"></span>
        </div>
      </div>
    </section>

    <section class="method" aria-labelledby="method-title">
      <div class="section-head">
        <p class="mono section-index">01 / 学习路径</p>
        <h2 id="method-title">认识它，检验它，<br>然后再见它。</h2>
        <p class="section-note">三个动作，循环往复。剩下的交给时间。</p>
      </div>
      <ol class="steps">
        <li v-for="step in steps" :key="step.no" class="step">
          <span class="step-no mono">{{ step.no }}</span>
          <div class="step-copy">
            <h3>{{ step.title }}</h3>
            <p>{{ step.body }}</p>
          </div>
          <router-link :to="step.to" class="step-link">
            {{ step.action }} <span aria-hidden="true">→</span>
          </router-link>
        </li>
      </ol>
    </section>

    <section class="tools" aria-labelledby="tools-title">
      <div class="tools-head">
        <p class="mono section-index">02 / 学习工具</p>
        <h2 id="tools-title">需要什么，直接从这里开始。</h2>
      </div>
      <div class="tool-list">
        <router-link v-for="tool in tools" :key="tool.to" :to="tool.to" class="tool-row">
          <span class="tool-no mono">{{ tool.no }}</span>
          <span class="tool-copy">
            <span class="tool-label">{{ tool.label }}</span>
            <span class="tool-note">{{ tool.note }}</span>
          </span>
          <span class="tool-arrow" aria-hidden="true">↗</span>
        </router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home {
  width: 100%;
}

/* ── Hero ───────────────────────────────────────────── */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  align-items: center;
  gap: clamp(32px, 5vw, 72px);
  padding: clamp(24px, 4.5vw, 56px) 0 88px;
}

.kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--rule);
  border-radius: var(--radius-pill);
  background: var(--wash);
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.kicker-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--glass);
}

.hero h1 {
  margin: 24px 0 22px;
  font-size: clamp(40px, 5vw, 68px);
  font-weight: 600;
  line-height: 1.1;
  letter-spacing: -0.04em;
}
.mark {
  position: relative;
  display: inline-block;
  z-index: 0;
  white-space: nowrap;
}
.mark::after {
  content: '';
  position: absolute;
  left: -0.06em;
  right: -0.06em;
  bottom: 0.06em;
  height: 0.34em;
  border-radius: 4px;
  background: var(--sun);
  z-index: -1;
  transform: rotate(-1.2deg);
  transform-origin: left center;
}

.lede {
  max-width: 30em;
  margin-bottom: 32px;
  color: var(--muted);
  font-size: 17px;
  line-height: 1.85;
}

.hero-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 18px;
}
.cta-primary {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 14px 24px;
  border-radius: var(--radius-pill);
  background: var(--ink);
  color: #ffffff;
  font-size: 15px;
  font-weight: 600;
  box-shadow: 0 10px 26px rgba(22, 22, 21, 0.16);
  transition: transform 0.3s var(--ease-out), background-color 0.2s var(--ease-out), box-shadow 0.3s var(--ease-out);
}
.cta-primary:hover {
  color: #ffffff;
  background: var(--ink-soft);
  transform: translateY(-2px);
  box-shadow: 0 14px 32px rgba(22, 22, 21, 0.2);
}
.cta-arrow { transition: transform 0.3s var(--ease-out); }
.cta-primary:hover .cta-arrow { transform: translateX(4px); }

.cta-quiet {
  padding: 8px 2px;
  border-bottom: 1px solid var(--faint);
  color: var(--ink);
  font-size: 14px;
  font-weight: 500;
  transition: border-color 0.2s var(--ease-out);
}
.cta-quiet:hover { border-color: var(--ink); color: var(--ink); }

.facts {
  display: flex;
  flex-wrap: wrap;
  gap: 20px 40px;
  margin-top: 40px;
  padding-top: 24px;
  border-top: 1px solid var(--rule);
}
.fact { min-width: 86px; }
.fact dt {
  margin-bottom: 4px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.04em;
}
.fact dd {
  color: var(--ink);
  font-size: 30px;
  font-weight: 600;
  line-height: 1.1;
  letter-spacing: -0.04em;
  font-variant-numeric: tabular-nums;
}
.fact .unit {
  margin-left: 4px;
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
  letter-spacing: 0;
}

/* ── Signature: the word stage ──────────────────────── */
.word-stage {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 452px;
  padding: 26px 28px 22px;
  overflow: hidden;
  border: 1px solid var(--rule);
  border-radius: 32px;
  background: linear-gradient(150deg, #fbfbf9 0%, var(--wash) 62%, #eeeeea 100%);
  box-shadow: var(--shadow-soft);
}
.word-stage::before {
  content: '';
  position: absolute;
  top: -90px;
  right: -70px;
  width: 230px;
  height: 230px;
  border-radius: 50%;
  background: var(--lilac);
  filter: blur(10px);
  opacity: 0.7;
  pointer-events: none;
}
.word-stage::after {
  content: '';
  position: absolute;
  left: -50px;
  bottom: 80px;
  width: 130px;
  height: 130px;
  border-radius: 50%;
  background: var(--sun);
  filter: blur(26px);
  opacity: 0.34;
  pointer-events: none;
}

.stage-head,
.stage-foot {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.08em;
}
.stage-head { text-transform: uppercase; }

.stage-body {
  position: relative;
  z-index: 1;
  flex: 1;
  display: flex;
  align-items: center;
  padding: 22px 0;
}

.word-block {
  width: 100%;
  min-width: 0;
}
.level-tag {
  display: inline-block;
  margin-bottom: 20px;
  padding: 4px 10px;
  border-radius: var(--radius-pill);
  background: var(--sun);
  color: var(--ink);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.06em;
}
.word {
  margin-bottom: 12px;
  color: var(--ink);
  font-size: clamp(40px, 5.2vw, 74px);
  font-weight: 600;
  line-height: 0.98;
  letter-spacing: -0.055em;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.phonetic {
  margin-bottom: 22px;
  color: var(--muted);
  font-size: 13px;
  letter-spacing: 0.01em;
}
.meaning {
  max-width: 100%;
  color: var(--ink-soft);
  font-size: clamp(22px, 2.6vw, 34px);
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}
.stage-empty {
  color: var(--muted);
  font-size: 12px;
  letter-spacing: 0.08em;
}

.stage-foot {
  position: relative;
  z-index: 1;
  padding-top: 16px;
  border-top: 1px solid rgba(22, 22, 21, 0.08);
}
.stage-dots {
  display: flex;
  align-items: center;
  gap: 5px;
}
.dot {
  width: 7px;
  height: 7px;
  padding: 0;
  border-radius: var(--radius-pill);
  background: var(--faint);
  transition: width 0.3s var(--ease-out), background-color 0.2s var(--ease-out);
}
.dot:hover { background: var(--muted); transform: none; }
.dot.active { width: 22px; background: var(--ink); }

.stage-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
}
.stage-link:hover { color: var(--accent-ink); }

.stage-progress {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 3px;
  background: rgba(22, 22, 21, 0.05);
}
.stage-progress span {
  display: block;
  height: 100%;
  background: var(--ink);
  transform-origin: left center;
  animation: stage-fill 4.8s linear forwards;
}
.word-stage.paused .stage-progress span { animation-play-state: paused; }
@keyframes stage-fill {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
}

.word-enter { animation: word-in 0.42s var(--ease-out) both; }
@keyframes word-in {
  from { opacity: 0; transform: translateY(14px); }
  to { opacity: 1; transform: translateY(0); }
}

/* ── Method ─────────────────────────────────────────── */
.method {
  display: grid;
  grid-template-columns: minmax(0, 0.82fr) minmax(0, 1.18fr);
  gap: clamp(32px, 6vw, 96px);
  padding: 88px 0 80px;
  border-top: 1px solid var(--rule);
}
.section-head { align-self: start; }
.section-index {
  margin-bottom: 18px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.section-head h2,
.tools-head h2 {
  color: var(--ink);
  font-size: clamp(30px, 3.6vw, 48px);
  font-weight: 600;
  line-height: 1.14;
  letter-spacing: -0.035em;
}
.section-note {
  max-width: 20em;
  margin-top: 18px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.8;
}

.steps {
  list-style: none;
  border-top: 1px solid var(--rule);
}
.step {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) auto;
  gap: 18px;
  align-items: start;
  padding: 28px 0;
  border-bottom: 1px solid var(--rule);
}
.step-no {
  padding-top: 6px;
  color: var(--faint);
  font-size: 11px;
  letter-spacing: 0.04em;
}
.step-copy h3 {
  margin-bottom: 7px;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.02em;
}
.step-copy p {
  max-width: 30em;
  color: var(--muted);
  font-size: 14.5px;
  line-height: 1.8;
}
.step-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding-top: 4px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
}
.step-link span { transition: transform 0.25s var(--ease-out); }
.step-link:hover { color: var(--accent-ink); }
.step-link:hover span { transform: translateX(3px); }

/* ── Tools index ────────────────────────────────────── */
.tools {
  margin: 8px 0 56px;
  padding: clamp(28px, 4.5vw, 56px);
  border: 1px solid var(--rule);
  border-radius: 32px;
  background: var(--wash);
}
.tools-head { margin-bottom: 36px; }
.tool-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 48px;
  border-top: 1px solid rgba(22, 22, 21, 0.08);
}
.tool-row {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: baseline;
  padding: 18px 0;
  border-bottom: 1px solid rgba(22, 22, 21, 0.08);
  color: var(--ink);
  transition: padding-left 0.25s var(--ease-out);
}
.tool-row:hover { padding-left: 6px; color: var(--ink); }
.tool-no { color: var(--faint); font-size: 10.5px; }
.tool-copy { min-width: 0; }
.tool-label {
  display: block;
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.3;
}
.tool-note {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.55;
}
.tool-arrow {
  color: var(--faint);
  font-size: 15px;
  transition: transform 0.25s var(--ease-out), color 0.2s var(--ease-out);
}
.tool-row:hover .tool-arrow { color: var(--ink); transform: translate(2px, -2px); }

/* ── Responsive ─────────────────────────────────────── */
@media (max-width: 960px) {
  .hero {
    grid-template-columns: minmax(0, 1fr);
    gap: 40px;
    padding: 24px 0 64px;
  }
  .word-stage { min-height: 400px; }
  .word { font-size: clamp(40px, 8vw, 68px); }
  .method {
    grid-template-columns: minmax(0, 1fr);
    gap: 32px;
    padding: 64px 0 56px;
  }
  .section-note { max-width: 30em; }
  .tool-list { grid-template-columns: minmax(0, 1fr); }
}

@media (max-width: 640px) {
  .hero h1 { font-size: clamp(40px, 11.5vw, 58px); margin: 20px 0 18px; }
  .lede { font-size: 16px; line-height: 1.8; margin-bottom: 26px; }
  .facts { gap: 18px 28px; margin-top: 32px; }
  .fact dd { font-size: 26px; }
  .word-stage { min-height: 360px; padding: 22px 20px 18px; border-radius: 26px; }
  .word { font-size: clamp(36px, 11vw, 56px); }
  .meaning { font-size: 22px; }
  .step {
    grid-template-columns: 28px minmax(0, 1fr);
    gap: 12px;
    padding: 24px 0;
  }
  .step-link { grid-column: 2; justify-self: start; margin-top: 8px; }
  .tools { border-radius: 26px; padding: 28px 20px; margin-bottom: 40px; }
}

@media (max-width: 380px) {
  .hero h1 { font-size: 38px; }
  .word { font-size: 34px; }
}

@media (prefers-reduced-motion: reduce) {
  .stage-progress span { animation: none; transform: scaleX(1); opacity: 0.3; }
  .word-enter { animation: none; }
  .cta-primary:hover { transform: none; }
}
</style>
