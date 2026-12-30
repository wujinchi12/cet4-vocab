<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { addWrongAnswers, getWords, getWrongAnswerCount, getWrongAnswers, updateProgress } from '../api'
import { useAuthStore } from '../stores/auth'
import { useLevel } from '../composables/useLevel'
import { useSpeech } from '../composables/useSpeech'

const auth = useAuthStore()
const { level } = useLevel()
const { speak, speaking, supported, cancel } = useSpeech()

const STEP_SETUP = 'setup'
const STEP_QUIZ = 'quiz'
const STEP_RESULT = 'result'

const step = ref(STEP_SETUP)
const count = ref(10)
const source = ref('random')
const wrongCount = ref(0)
const loading = ref(false)
const loadError = ref('')

const questions = ref([])
const index = ref(0)
const input = ref('')
const status = ref('answering') // answering | correct | wrong
const revealed = ref(false)
const results = ref([])
const inputEl = ref(null)
const saveWarning = ref(false)
let playTimer = null

const current = computed(() => questions.value[index.value] || null)
const total = computed(() => questions.value.length)
const score = computed(() => results.value.filter((r) => r.isCorrect).length)
const accuracy = computed(() => (total.value ? Math.round((score.value / total.value) * 100) : 0))
const wrongResults = computed(() => results.value.filter((r) => !r.isCorrect))
const lastResult = computed(() => results.value[results.value.length - 1] || null)
const levelLabel = computed(() => (level.value === 'cet4' ? '四级 CET-4' : '六级 CET-6'))
const progressPercent = computed(() => {
  if (!total.value) return 0
  const done = index.value + (status.value === 'answering' ? 0 : 1)
  return Math.min(100, (done / total.value) * 100)
})

function usPhonetic(raw) {
  if (!raw) return ''
  const us = raw.match(/美\s*(\[[^\]]+\])/)
  if (us) return us[1]
  const uk = raw.match(/英\s*(\[[^\]]+\])/)
  return uk ? uk[1] : raw
}

const currentPhonetic = computed(() => usPhonetic(current.value?.phonetic || ''))

const correctDiff = computed(() => {
  if (status.value !== 'wrong' || !current.value) return []
  const correct = current.value.english.trim()
  const user = (lastResult.value?.userAnswer || '').toLowerCase()
  return correct.split('').map((ch, i) => ({ ch, ok: user[i] === ch.toLowerCase() }))
})

const userDiff = computed(() => {
  if (status.value !== 'wrong') return []
  const correct = (current.value?.english || '').trim().toLowerCase()
  const user = lastResult.value?.userAnswer || ''
  return user.split('').map((ch, i) => ({ ch, ok: ch.toLowerCase() === (correct[i] || '') }))
})

function clean(s) {
  return String(s || '').trim().toLowerCase().replace(/\s+/g, ' ')
}

function validWord(w) {
  return !!w
    && typeof w.english === 'string'
    && typeof w.chinese === 'string'
    && /^[a-zA-Z][a-zA-Z\- ]{1,29}$/.test(w.english.trim())
    && w.chinese.trim().length > 0
}

function shuffle(list) {
  const arr = [...list]
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
  }
  return arr
}

function clearPlayTimer() {
  if (playTimer) {
    clearTimeout(playTimer)
    playTimer = null
  }
}

function playWord(rate = 0.9) {
  if (!current.value || !supported.value) return
  speak(current.value.english.trim(), 'en-US', rate)
}

function schedulePlay(delay = 300, rate = 0.9) {
  clearPlayTimer()
  playTimer = setTimeout(() => {
    if (step.value === STEP_QUIZ) playWord(rate)
  }, delay)
}

async function focusInput() {
  await nextTick()
  inputEl.value?.focus()
}

async function refreshWrongCount() {
  if (!auth.isLoggedIn) {
    wrongCount.value = 0
    return
  }
  try {
    const { data } = await getWrongAnswerCount()
    wrongCount.value = Number(data?.count) || 0
  } catch {
    wrongCount.value = 0
  }
}

async function startRound() {
  if (loading.value) return
  loadError.value = ''
  loading.value = true
  cancel()
  clearPlayTimer()
  try {
    let pool = []
    const useWrong = source.value === 'wrong' && auth.isLoggedIn && wrongCount.value > 0
    if (useWrong) {
      const { data } = await getWrongAnswers({ page: 1, size: 100 })
      pool = (data.items || [])
        .map((it) => ({ id: it.word_id, english: it.english, chinese: it.chinese }))
        .filter(validWord)
    }
    if (!pool.length) {
      const probe = await getWords({ level: level.value, size: 1 })
      const totalWords = Number(probe.data?.total) || 0
      const size = 60
      const pages = Math.max(1, Math.ceil(totalWords / size))
      const page = 1 + Math.floor(Math.random() * pages)
      const { data } = await getWords({ level: level.value, size, page })
      pool = (data.items || []).filter(validWord)
    }
    const seen = new Set()
    pool = pool.filter((w) => {
      const key = clean(w.english)
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
    if (!pool.length) throw new Error('empty pool')

    questions.value = shuffle(pool).slice(0, Math.min(count.value, pool.length))
    index.value = 0
    results.value = []
    input.value = ''
    status.value = 'answering'
    revealed.value = false
    saveWarning.value = false
    step.value = STEP_QUIZ
    await focusInput()
    schedulePlay(320)
  } catch {
    loadError.value = '词库加载失败，请检查网络后重试。'
  } finally {
    loading.value = false
  }
}

function recordResult(userAnswer, isCorrect) {
  const q = current.value
  if (!q) return
  status.value = isCorrect ? 'correct' : 'wrong'
  results.value.push({
    id: q.id,
    word: q.english.trim(),
    userAnswer,
    isCorrect,
    chinese: q.chinese,
    phonetic: q.phonetic || '',
  })
  if (auth.isLoggedIn && q.id) {
    updateProgress(q.id, isCorrect).catch(() => { saveWarning.value = true })
    if (!isCorrect) {
      addWrongAnswers({
        words: [{
          word_id: q.id,
          user_answer: userAnswer,
          correct_answer: q.english.trim(),
          quiz_type: 'dictation',
        }],
      }).catch(() => { saveWarning.value = true })
    }
  }
  if (!isCorrect) {
    clearPlayTimer()
    playTimer = setTimeout(() => {
      if (step.value === STEP_QUIZ && status.value === 'wrong') playWord(0.9)
    }, 650)
  }
}

function submitAnswer() {
  if (status.value !== 'answering' || !current.value) return
  const user = input.value.trim()
  if (!user) return
  recordResult(user, clean(user) === clean(current.value.english))
}

function giveUp() {
  if (status.value !== 'answering' || !current.value) return
  recordResult('', false)
}

function nextQuestion() {
  if (status.value === 'answering') return
  if (index.value < questions.value.length - 1) {
    index.value += 1
    input.value = ''
    status.value = 'answering'
    revealed.value = false
    focusInput()
    schedulePlay(300)
  } else {
    finishRound()
  }
}

function handlePrimary() {
  if (status.value === 'answering') submitAnswer()
  else nextQuestion()
}

function finishRound() {
  clearPlayTimer()
  cancel()
  step.value = STEP_RESULT
  refreshWrongCount()
}

function showHint() {
  if (status.value === 'answering') revealed.value = true
}

function retryRound() {
  startRound()
}

function backToSetup() {
  clearPlayTimer()
  cancel()
  step.value = STEP_SETUP
  refreshWrongCount()
}

watch(() => auth.isLoggedIn, () => {
  refreshWrongCount()
  if (!auth.isLoggedIn && source.value === 'wrong') source.value = 'random'
})

onMounted(refreshWrongCount)

onBeforeUnmount(() => {
  clearPlayTimer()
  cancel()
})
</script>

<template>
  <div class="dictation-page">
    <header class="page-head">
      <p class="page-kicker mono">DICTATION</p>
      <h2>听写练习</h2>
      <p class="page-lede">
        听发音，写出你听到的单词。拼错的词会自动进错题本，并按间隔重复安排下一次复习。
      </p>
    </header>

    <!-- ── Setup ─────────────────────────────────── -->
    <section v-if="step === STEP_SETUP" class="setup-card">
      <div class="setup-level">
        <span class="level-dot" aria-hidden="true"></span>
        当前词库：<strong>{{ levelLabel }}</strong>
        <span class="setup-level-hint">可在顶部切换四级 / 六级</span>
      </div>

      <div class="setup-fields">
        <label class="field">
          <span class="field-label">题量</span>
          <select v-model.number="count">
            <option :value="10">10 题 · 约 3 分钟</option>
            <option :value="20">20 题 · 约 6 分钟</option>
          </select>
        </label>
        <label class="field">
          <span class="field-label">词汇来源</span>
          <select v-model="source">
            <option value="random">随机词汇（{{ levelLabel }}）</option>
            <option value="wrong" :disabled="!auth.isLoggedIn || wrongCount === 0">
              错题本听写 {{ wrongCount > 0 ? `（${wrongCount} 个词）` : '（暂无错词）' }}
            </option>
          </select>
        </label>
      </div>

      <p v-if="!auth.isLoggedIn" class="setup-note">
        当前未登录：可以练习，但本轮成绩不会保存。登录后可同步学习进度，并自动收集拼错的词。
      </p>
      <p v-else-if="wrongCount === 0" class="setup-note">
        错题本还是空的。先去闪卡、测验或听写几轮，拼错的词会自动出现在这里。
      </p>
      <p v-if="loadError" class="error-msg" role="alert">{{ loadError }}</p>

      <button type="button" class="btn-primary start-btn" :disabled="loading" @click="startRound">
        {{ loading ? '正在准备…' : '开始听写' }}
      </button>

      <ul class="feature-row">
        <li>听发音拼写</li>
        <li>即时逐字母纠错</li>
        <li>自动收集错词</li>
        <li>支持慢速播放</li>
      </ul>
    </section>

    <!-- ── Quiz ──────────────────────────────────── -->
    <section v-else-if="step === STEP_QUIZ" class="quiz-wrap">
      <div class="quiz-top">
        <span class="mono quiz-count">{{ String(index + 1).padStart(2, '0') }} / {{ String(total).padStart(2, '0') }}</span>
        <div class="quiz-progress" role="progressbar" :aria-valuenow="Math.round(progressPercent)" aria-valuemin="0" aria-valuemax="100">
          <span :style="{ width: progressPercent + '%' }"></span>
        </div>
        <span class="mono quiz-level">{{ level === 'cet4' ? 'CET-4' : 'CET-6' }}</span>
      </div>

      <div class="stage-card">
        <p class="stage-kicker mono">LISTEN &amp; SPELL</p>

        <button
          type="button"
          class="play-btn"
          :class="{ playing: speaking }"
          :disabled="!supported"
          :aria-label="`播放第 ${index + 1} 题的发音`"
          @click="playWord(0.9)"
        >
          <svg viewBox="0 0 24 24" width="34" height="34" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
            <path d="M4 9v6h4l5 4V5L8 9H4z" />
            <path d="M16.5 8.5a5 5 0 0 1 0 7" />
            <path d="M19 6a8.5 8.5 0 0 1 0 12" />
          </svg>
        </button>
        <p class="play-caption">{{ speaking ? '正在朗读…' : '点击再听一遍' }}</p>
        <button type="button" class="slow-btn" :disabled="!supported" @click="playWord(0.55)">慢速播放</button>
        <p v-if="!supported" class="tts-warning">当前浏览器不支持语音合成，已改为看释义拼写。</p>

        <form class="answer-form" @submit.prevent="handlePrimary">
          <input
            ref="inputEl"
            v-model="input"
            class="answer-input"
            :class="status"
            type="text"
            inputmode="latin"
            autocomplete="off"
            autocapitalize="off"
            autocorrect="off"
            spellcheck="false"
            placeholder="在这里输入你听到的单词"
            :readonly="status !== 'answering'"
            aria-label="输入听到的单词"
          />

          <div v-if="(revealed || !supported) && status === 'answering' && current" class="hint-box">
            <span class="hint-label mono">提示</span>
            <span class="hint-meaning">{{ current.chinese }}</span>
            <span class="hint-meta mono">首字母 {{ current.english.trim()[0] }} · 共 {{ current.english.trim().length }} 个字符</span>
          </div>

          <div v-if="status === 'answering'" class="action-row">
            <button type="button" class="btn-outline" :disabled="revealed || !current" @click="showHint">提示</button>
            <button type="button" class="btn-quiet" :disabled="!current" @click="giveUp">不会，看答案</button>
            <button type="submit" class="btn-primary submit-btn" :disabled="!input.trim()">提交</button>
          </div>
          <div v-else class="action-row">
            <button type="button" class="btn-outline" @click="playWord(0.9)">再听一遍</button>
            <button type="submit" class="btn-primary submit-btn next-btn">下一题 →</button>
          </div>
        </form>

        <div v-if="status === 'correct'" class="feedback correct">
          <p class="feedback-title">拼写正确 <span aria-hidden="true">✓</span></p>
          <p class="feedback-word">{{ current.english }}</p>
          <p class="feedback-meta">
            <span v-if="currentPhonetic" class="mono">{{ currentPhonetic }}</span>
            <span>{{ current.chinese }}</span>
          </p>
        </div>

        <div v-else-if="status === 'wrong'" class="feedback wrong">
          <p class="feedback-title">差一点，把它的拼写看清楚</p>
          <div class="diff-line">
            <span class="diff-label">你的拼写</span>
            <span v-if="lastResult && lastResult.userAnswer" class="diff-letters mono">
              <span v-for="(l, i) in userDiff" :key="i" :class="l.ok ? 'ok' : 'bad'">{{ l.ch }}</span>
            </span>
            <span v-else class="diff-empty">（未作答）</span>
          </div>
          <div class="diff-line">
            <span class="diff-label">正确拼写</span>
            <span class="diff-letters mono">
              <span v-for="(l, i) in correctDiff" :key="i" :class="l.ok ? 'ok' : 'bad'">{{ l.ch }}</span>
            </span>
          </div>
          <p class="feedback-meta">
            <span v-if="currentPhonetic" class="mono">{{ currentPhonetic }}</span>
            <span>{{ current.chinese }}</span>
          </p>
        </div>
      </div>
    </section>

    <!-- ── Result ────────────────────────────────── -->
    <section v-else class="result-wrap">
      <div class="result-card">
        <p class="stage-kicker mono">ROUND COMPLETE</p>
        <div class="score-line">
          <span class="score-big">{{ score }}</span>
          <span class="score-total">/ {{ total }}</span>
        </div>
        <p class="score-caption">
          答对 {{ score }} 题，正确率 {{ accuracy }}%
          <template v-if="total - score > 0">，还有 {{ total - score }} 个词需要再见一面。</template>
          <template v-else>，全部拼写正确！</template>
        </p>

        <div class="result-stats">
          <div class="stat">
            <span class="stat-num good">{{ score }}</span>
            <span class="stat-label mono">正确</span>
          </div>
          <div class="stat">
            <span class="stat-num bad">{{ total - score }}</span>
            <span class="stat-label mono">错误</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ accuracy }}<span class="stat-unit">%</span></span>
            <span class="stat-label mono">正确率</span>
          </div>
        </div>

        <p v-if="auth.isLoggedIn" class="save-note">
          已同步到学习进度，拼错的词已加入错题本。{{ saveWarning ? '部分记录可能未保存。' : '' }}
        </p>
        <p v-else class="save-note">
          当前未登录，本轮记录不会保存。<router-link to="/login">登录</router-link>后可同步进度并自动收集错词。
        </p>

        <div v-if="wrongResults.length" class="wrong-review">
          <p class="review-title mono">需要再看一眼的词 · {{ wrongResults.length }}</p>
          <div v-for="r in wrongResults" :key="r.id + '-' + r.word" class="wrong-row">
            <div class="wrong-main">
              <span class="wrong-word">{{ r.word }}</span>
              <span class="wrong-meaning">{{ r.chinese }}</span>
            </div>
            <div class="wrong-sub">
              <span class="wrong-you">你写的：{{ r.userAnswer || '未作答' }}</span>
              <button type="button" class="mini-speak" :aria-label="`朗读 ${r.word}`" @click="speak(r.word, 'en-US', 0.85)">
                <svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M4 9v6h4l5 4V5L8 9H4z" />
                  <path d="M16.5 8.5a5 5 0 0 1 0 7" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        <div class="result-actions">
          <button type="button" class="btn-primary" :disabled="loading" @click="retryRound">{{ loading ? '准备中…' : '再来一轮' }}</button>
          <button type="button" class="btn-outline" @click="backToSetup">调整设置</button>
          <router-link v-if="auth.isLoggedIn" to="/wrong-answers" class="btn-outline link-btn">查看错题本</router-link>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.dictation-page {
  max-width: 760px;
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
  max-width: 32em;
  color: var(--muted);
  font-size: 15.5px;
  line-height: 1.8;
}

/* ── Setup ─────────────────────────────────────────── */
.setup-card {
  padding: clamp(24px, 4vw, 40px);
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 28px;
  box-shadow: var(--shadow-soft);
}
.setup-level {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 26px;
  color: var(--ink-soft);
  font-size: 14px;
}
.setup-level strong { font-weight: 600; color: var(--ink); }
.level-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--glass); }
.setup-level-hint { color: var(--muted); font-size: 12.5px; margin-left: 4px; }

.setup-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}
.field { display: flex; flex-direction: column; gap: 7px; min-width: 0; }
.field-label {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.05em;
}
.field select { width: 100%; min-width: 0; }

.setup-note {
  margin-bottom: 20px;
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--wash);
  color: var(--muted);
  font-size: 13px;
  line-height: 1.75;
}
.error-msg {
  margin-bottom: 16px;
  color: var(--danger);
  font-size: 13.5px;
}
.start-btn {
  width: 100%;
  padding: 14px 24px;
  border-radius: var(--radius-pill);
  font-size: 16px;
  font-weight: 600;
}
.feature-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px 18px;
  margin-top: 22px;
  list-style: none;
  color: var(--muted);
  font-size: 12.5px;
}
.feature-row li { display: inline-flex; align-items: center; gap: 7px; white-space: nowrap; }
.feature-row li::before {
  content: '';
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--faint);
}

/* ── Quiz ──────────────────────────────────────────── */
.quiz-top {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}
.quiz-count { color: var(--muted); font-size: 12px; letter-spacing: 0.04em; white-space: nowrap; }
.quiz-level { color: var(--muted); font-size: 11px; letter-spacing: 0.05em; white-space: nowrap; }
.quiz-progress {
  flex: 1;
  height: 4px;
  border-radius: 999px;
  background: var(--rule);
  overflow: hidden;
}
.quiz-progress span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--ink);
  transition: width 0.35s var(--ease-out);
}

.stage-card {
  position: relative;
  padding: clamp(28px, 4.5vw, 46px) clamp(20px, 4vw, 40px) clamp(26px, 4vw, 38px);
  overflow: hidden;
  text-align: center;
  background: linear-gradient(155deg, #fbfbf9 0%, var(--wash) 64%, #eeeeea 100%);
  border: 1px solid var(--rule);
  border-radius: 32px;
  box-shadow: var(--shadow-soft);
}
.stage-card::before {
  content: '';
  position: absolute;
  top: -80px;
  right: -60px;
  width: 200px;
  height: 200px;
  border-radius: 50%;
  background: var(--lilac);
  filter: blur(12px);
  opacity: 0.7;
  pointer-events: none;
}
.stage-kicker {
  position: relative;
  z-index: 1;
  margin-bottom: 22px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.1em;
}

.play-btn {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 96px;
  height: 96px;
  padding: 0;
  border-radius: 50%;
  background: var(--ink);
  color: #ffffff;
  box-shadow: 0 14px 30px rgba(22, 22, 21, 0.2);
  transition: transform 0.25s var(--ease-out), background-color 0.2s var(--ease-out), box-shadow 0.25s var(--ease-out);
}
.play-btn:hover:not(:disabled) {
  transform: translateY(-3px);
  background: var(--ink-soft);
  box-shadow: 0 18px 36px rgba(22, 22, 21, 0.24);
}
.play-btn:active:not(:disabled) { transform: translateY(-1px); }
.play-btn.playing {
  background: var(--accent-ink);
  box-shadow: 0 0 0 10px rgba(0, 157, 255, 0.14), 0 14px 30px rgba(0, 102, 204, 0.25);
}
.play-btn:disabled { opacity: 0.35; box-shadow: none; }

.play-caption {
  position: relative;
  z-index: 1;
  margin-top: 12px;
  color: var(--muted);
  font-size: 12.5px;
}
.slow-btn {
  position: relative;
  z-index: 1;
  margin-top: 10px;
  padding: 5px 14px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--rule);
  background: var(--canvas);
  color: var(--ink-soft);
  font-size: 12px;
  font-weight: 500;
}
.slow-btn:hover:not(:disabled) { background: var(--ink); color: #ffffff; border-color: var(--ink); transform: none; }
.slow-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.tts-warning { margin-top: 12px; color: var(--warning); font-size: 12.5px; }

.answer-form {
  position: relative;
  z-index: 1;
  max-width: 520px;
  margin: 26px auto 0;
}
.answer-input {
  width: 100%;
  padding: 16px 18px;
  text-align: center;
  font-family: var(--font-mono);
  font-size: clamp(22px, 3.4vw, 30px);
  font-weight: 500;
  letter-spacing: 0.04em;
  color: var(--ink);
  background: var(--canvas);
  border: 1.5px solid var(--rule);
  border-radius: 18px;
  transition: border-color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out), background-color 0.2s var(--ease-out);
}
.answer-input::placeholder {
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 400;
  letter-spacing: 0;
  color: var(--muted);
}
.answer-input:focus {
  outline: none;
  border-color: var(--ink);
  background: var(--canvas);
  box-shadow: 0 0 0 4px rgba(22, 22, 21, 0.07);
}
.answer-input.correct {
  border-color: var(--success);
  background: rgba(31, 122, 85, 0.06);
  box-shadow: 0 0 0 4px rgba(31, 122, 85, 0.1);
  color: var(--success);
}
.answer-input.wrong {
  border-color: var(--danger);
  background: rgba(185, 56, 50, 0.05);
  box-shadow: 0 0 0 4px rgba(185, 56, 50, 0.08);
  color: var(--danger);
}
.answer-input:read-only { cursor: default; }

.hint-box {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 6px 10px;
  margin-top: 14px;
  padding: 11px 14px;
  border-radius: 14px;
  background: var(--canvas);
  border: 1px dashed var(--faint);
  font-size: 13.5px;
  line-height: 1.6;
}
.hint-label {
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--sun);
  color: var(--ink);
  font-size: 10.5px;
  font-weight: 600;
}
.hint-meaning { color: var(--ink); font-weight: 500; overflow-wrap: anywhere; }
.hint-meta { color: var(--muted); font-size: 11.5px; white-space: nowrap; }

.action-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 18px;
}
.action-row button {
  min-width: 104px;
  padding: 11px 20px;
  border-radius: var(--radius-pill);
  font-size: 14px;
  font-weight: 500;
}
.btn-quiet {
  background: transparent;
  color: var(--muted);
  padding-left: 10px;
  padding-right: 10px;
}
.btn-quiet:hover:not(:disabled) { color: var(--ink); background: rgba(22, 22, 21, 0.05); transform: none; }
.submit-btn { font-weight: 600; min-width: 128px !important; }

.feedback {
  position: relative;
  z-index: 1;
  margin-top: 24px;
  padding-top: 22px;
  border-top: 1px solid rgba(22, 22, 21, 0.08);
}
.feedback-title {
  margin-bottom: 10px;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 0.01em;
}
.feedback.correct .feedback-title { color: var(--success); }
.feedback.wrong .feedback-title { color: var(--danger); }
.feedback-word {
  font-size: clamp(30px, 4vw, 40px);
  font-weight: 600;
  letter-spacing: -0.035em;
  color: var(--ink);
  line-height: 1.15;
  overflow-wrap: anywhere;
}
.feedback-meta {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px 14px;
  margin-top: 10px;
  color: var(--ink-soft);
  font-size: 15px;
  line-height: 1.6;
}
.feedback-meta .mono { color: var(--muted); font-size: 12.5px; }

.diff-line {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 6px 12px;
  margin-bottom: 8px;
}
.diff-label {
  color: var(--muted);
  font-size: 12px;
  min-width: 56px;
  text-align: right;
}
.diff-letters {
  display: inline-flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 1px;
  font-size: clamp(22px, 3.4vw, 30px);
  font-weight: 600;
  line-height: 1.3;
}
.diff-letters span {
  display: inline-block;
  min-width: 0.72em;
  text-align: center;
  border-radius: 5px;
}
.diff-letters span.ok { color: var(--ink); }
.diff-letters span.bad {
  color: var(--danger);
  background: rgba(185, 56, 50, 0.1);
  text-decoration: underline;
  text-decoration-thickness: 2px;
  text-underline-offset: 4px;
}
.diff-empty { color: var(--muted); font-size: 15px; }

/* ── Result ────────────────────────────────────────── */
.result-card {
  padding: clamp(28px, 4.5vw, 48px) clamp(20px, 4vw, 40px);
  text-align: center;
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 32px;
  box-shadow: var(--shadow-soft);
}
.score-line {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8px;
  margin-top: 4px;
}
.score-big {
  font-size: clamp(72px, 13vw, 116px);
  font-weight: 600;
  line-height: 1;
  letter-spacing: -0.06em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.score-total {
  font-size: clamp(24px, 4vw, 34px);
  font-weight: 500;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.score-caption {
  margin: 10px auto 24px;
  max-width: 30em;
  color: var(--ink-soft);
  font-size: 15.5px;
  line-height: 1.8;
}
.result-stats {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-bottom: 22px;
}
.stat {
  flex: 1;
  max-width: 140px;
  padding: 14px 10px;
  border-radius: 18px;
  background: var(--wash);
}
.stat-num {
  display: block;
  font-size: 26px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.03em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.stat-num.good { color: var(--success); }
.stat-num.bad { color: var(--danger); }
.stat-unit { font-size: 14px; font-weight: 500; margin-left: 1px; }
.stat-label {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.06em;
}
.save-note {
  margin: 0 auto 22px;
  max-width: 34em;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.75;
}
.save-note a { color: var(--accent-ink); font-weight: 500; }

.wrong-review {
  margin: 26px 0 4px;
  text-align: left;
  border-top: 1px solid var(--rule);
  padding-top: 22px;
}
.review-title {
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.06em;
}
.wrong-row {
  padding: 14px 16px;
  margin-bottom: 8px;
  border-radius: 16px;
  background: var(--wash);
}
.wrong-main {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px 12px;
}
.wrong-word {
  font-size: 21px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--ink);
  overflow-wrap: anywhere;
}
.wrong-meaning { color: var(--ink-soft); font-size: 13.5px; overflow-wrap: anywhere; }
.wrong-sub {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 6px;
}
.wrong-you { color: var(--danger); font-size: 12.5px; font-family: var(--font-mono); overflow-wrap: anywhere; }
.mini-speak {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 26px;
  height: 26px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid var(--rule);
  background: var(--canvas);
  color: var(--muted);
}
.mini-speak:hover { background: var(--ink); color: #ffffff; border-color: var(--ink); transform: none; }

.result-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 26px;
}
.result-actions > * {
  min-width: 128px;
  padding: 12px 22px;
  border-radius: var(--radius-pill);
  font-size: 14px;
  font-weight: 600;
  text-align: center;
}
.link-btn { display: inline-flex; align-items: center; justify-content: center; font-weight: 500; }
.link-btn:hover { color: var(--ink); background: var(--wash); }

@media (max-width: 640px) {
  .page-head h2 { font-size: 34px; }
  .page-lede { font-size: 15px; }
  .setup-fields { grid-template-columns: minmax(0, 1fr); }
  .stage-card { border-radius: 26px; }
  .play-btn { width: 84px; height: 84px; }
  .action-row button { min-width: 92px; padding: 10px 16px; }
  .result-card { border-radius: 26px; }
  .result-actions > * { flex: 1 1 140px; }
}

@media (prefers-reduced-motion: reduce) {
  .play-btn:hover:not(:disabled) { transform: none; }
  .quiz-progress span { transition: none; }
}
</style>
