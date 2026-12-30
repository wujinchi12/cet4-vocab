<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import grammarData from '../data/grammar.json'

const allQuestions = grammarData.questions
const meta = grammarData.meta

const STEP_SETUP = 'setup'
const STEP_QUIZ = 'quiz'
const STEP_RESULT = 'result'
const WRONG_KEY = 'grammar_wrong_ids_v1'

const step = ref(STEP_SETUP)
const category = ref('all')
const unit = ref('all')
const count = ref(10)
const scope = ref('all')
const loadError = ref('')

const wrongIds = ref([])
const questions = ref([])
const index = ref(0)
const selectedOption = ref(null)
const typed = ref('')
const status = ref('answering') // answering | correct | wrong
const results = ref([])
const inputEl = ref(null)
const nextBtn = ref(null)

const categoryStats = computed(() => {
  const map = new Map()
  for (const q of allQuestions) map.set(q.category, (map.get(q.category) || 0) + 1)
  return [...map.entries()].map(([name, total]) => ({ name, total }))
})
const unitStats = computed(() => {
  const map = new Map()
  for (const q of allQuestions) map.set(q.unit, (map.get(q.unit) || 0) + 1)
  return [...map.entries()].map(([name, total]) => ({ name, total }))
})
const availableUnits = computed(() => {
  const list = category.value === 'all' ? unitStats.value : unitStats.value.filter((u) => {
    const metaUnit = meta.units.find((x) => x.name === u.name)
    return metaUnit && metaUnit.category === category.value
  })
  return list
})

watch(category, () => {
  if (unit.value !== 'all' && !availableUnits.value.some((u) => u.name === unit.value)) unit.value = 'all'
})

const current = computed(() => questions.value[index.value] || null)
const total = computed(() => questions.value.length)
const score = computed(() => results.value.filter((r) => r.correct).length)
const accuracy = computed(() => (total.value ? Math.round((score.value / total.value) * 100) : 0))
const wrongResults = computed(() => results.value.filter((r) => !r.correct))
const progressPercent = computed(() => (total.value ? Math.min(100, ((index.value + (status.value === 'answering' ? 0 : 1)) / total.value) * 100) : 0))
const isLast = computed(() => index.value >= total.value - 1)

const promptParts = computed(() => {
  const raw = current.value?.prompt || ''
  const i = raw.indexOf('[[blank]]')
  if (i < 0) return { before: raw, after: '' }
  return { before: raw.slice(0, i), after: raw.slice(i + 8) }
})
const primaryAnswer = computed(() => current.value?.answers?.[0] || '')
const inputWidth = computed(() => {
  const maxLen = Math.max(4, ...(current.value?.answers || []).map((a) => a.length))
  return `${Math.min(34, Math.max(7, maxLen + 2))}ch`
})
const isLongOptions = computed(() => (current.value?.options || []).some((o) => o.length > 24))
const isDenseOptions = computed(() => (current.value?.options || []).length > 8 && !isLongOptions.value)

function normalize(s) {
  return String(s || '')
    .trim()
    .toLowerCase()
    .replace(/[’‘`´]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/\s+/g, ' ')
    .replace(/[.。]+$/, '')
}
const acceptedSet = computed(() => new Set((current.value?.answers || []).map(normalize)))
function isAccepted(text) {
  return acceptedSet.value.has(normalize(text))
}
function mediaUrl(name) {
  return `/grammar/media/${encodeURIComponent(name)}`
}
function shuffle(list) {
  const arr = [...list]
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
  }
  return arr
}

function loadWrongIds() {
  try {
    const raw = JSON.parse(localStorage.getItem(WRONG_KEY) || '[]')
    wrongIds.value = Array.isArray(raw) ? raw.filter((x) => typeof x === 'string') : []
  } catch {
    wrongIds.value = []
  }
}
function saveWrongIds() {
  try { localStorage.setItem(WRONG_KEY, JSON.stringify(wrongIds.value)) } catch { /* ignore */ }
}
function clearWrongIds() {
  wrongIds.value = []
  saveWrongIds()
  if (scope.value === 'wrong') scope.value = 'all'
}

function resetAnswer() {
  selectedOption.value = null
  typed.value = ''
  status.value = 'answering'
}

async function focusForQuestion() {
  await nextTick()
  if (current.value?.type === 'input') inputEl.value?.focus()
  else nextBtn.value?.focus?.()
}

function startQuiz(customIds = null) {
  loadError.value = ''
  let pool = allQuestions.slice()
  if (Array.isArray(customIds)) {
    const set = new Set(customIds)
    pool = pool.filter((q) => set.has(q.id))
  } else {
    if (scope.value === 'wrong') pool = pool.filter((q) => wrongIds.value.includes(q.id))
    if (category.value !== 'all') pool = pool.filter((q) => q.category === category.value)
    if (unit.value !== 'all') pool = pool.filter((q) => q.unit === unit.value)
  }
  if (!pool.length) {
    loadError.value = scope.value === 'wrong' && !Array.isArray(customIds)
      ? '错题记录为空，先做几道题吧。'
      : '这个范围里暂时没有题目，请换一个分类或单元。'
    return
  }
  const shuffled = shuffle(pool)
  const n = Number(count.value) === 0 ? shuffled.length : Math.min(Number(count.value), shuffled.length)
  questions.value = shuffled.slice(0, n)
  index.value = 0
  results.value = []
  resetAnswer()
  step.value = STEP_QUIZ
  focusForQuestion()
}

function finishAnswer(correct) {
  if (status.value !== 'answering' || !current.value) return
  const q = current.value
  const userAnswer = q.type === 'choice' ? (selectedOption.value || '') : typed.value.trim()
  status.value = correct ? 'correct' : 'wrong'
  results.value.push({ id: q.id, correct, userAnswer, question: q })
  if (correct) {
    if (wrongIds.value.includes(q.id)) {
      wrongIds.value = wrongIds.value.filter((x) => x !== q.id)
      saveWrongIds()
    }
  } else if (!wrongIds.value.includes(q.id)) {
    wrongIds.value = [...wrongIds.value, q.id]
    saveWrongIds()
  }
  nextTick(() => nextBtn.value?.focus?.())
}

function chooseOption(opt) {
  if (status.value !== 'answering') return
  selectedOption.value = opt
  finishAnswer(isAccepted(opt))
}

function submitTyped() {
  if (status.value !== 'answering') return
  const val = typed.value.trim()
  if (!val) return
  finishAnswer(isAccepted(val))
}

function giveUp() {
  if (status.value !== 'answering') return
  finishAnswer(false)
}

function nextQuestion() {
  if (status.value === 'answering') return
  if (index.value < questions.value.length - 1) {
    index.value += 1
    resetAnswer()
    focusForQuestion()
  } else {
    step.value = STEP_RESULT
  }
}

function retrySame() {
  startQuiz()
}

function retryRoundWrong() {
  const ids = results.value.filter((r) => !r.correct).map((r) => r.id)
  if (ids.length) startQuiz(ids)
}

function backToSetup() {
  step.value = STEP_SETUP
}

function optionClass(opt) {
  if (status.value === 'answering') return selectedOption.value === opt ? 'selected' : ''
  if (isAccepted(opt)) return 'correct'
  if (opt === selectedOption.value) return 'wrong'
  return 'dim'
}

function filledPrompt(q) {
  return (q.prompt || '').replace('[[blank]]', `【${q.answers?.[0] || ''}】`)
}

onMounted(loadWrongIds)
onBeforeUnmount(() => {})
</script>

<template>
  <div class="grammar-page">
    <header class="page-head">
      <p class="page-kicker mono">GRAMMAR PRACTICE</p>
      <h2>语法训练</h2>
      <p class="page-lede">
        来自《English Grammar In Use Exercises》的 545 组练习，拆成 636 道填空与选择题，按分类与单元刷题。做错的题会记在本机，随时重练。
      </p>
    </header>

    <!-- ── Setup ─────────────────────────────────── -->
    <section v-if="step === STEP_SETUP" class="setup-wrap">
      <div class="setup-card">
        <div class="setup-stats">
          <div class="s-stat"><span class="s-num">{{ allQuestions.length }}</span><span class="s-label mono">道题</span></div>
          <div class="s-stat"><span class="s-num">{{ meta.units.length }}</span><span class="s-label mono">个单元</span></div>
          <div class="s-stat"><span class="s-num">{{ meta.categories.length }}</span><span class="s-label mono">个分类</span></div>
          <div class="s-stat"><span class="s-num">{{ wrongIds.length }}</span><span class="s-label mono">道错题待重练</span></div>
        </div>

        <div class="setup-fields">
          <label class="field">
            <span class="field-label">语法分类</span>
            <select v-model="category">
              <option value="all">全部分类（{{ allQuestions.length }} 题）</option>
              <option v-for="c in categoryStats" :key="c.name" :value="c.name">{{ c.name }}（{{ c.total }}）</option>
            </select>
          </label>
          <label class="field">
            <span class="field-label">单元</span>
            <select v-model="unit">
              <option value="all">全部单元（{{ availableUnits.length }} 个）</option>
              <option v-for="u in availableUnits" :key="u.name" :value="u.name">{{ u.name }}（{{ u.total }}）</option>
            </select>
          </label>
          <label class="field">
            <span class="field-label">题量</span>
            <select v-model.number="count">
              <option :value="10">10 题</option>
              <option :value="20">20 题</option>
              <option :value="50">50 题</option>
              <option :value="0">全部（按范围）</option>
            </select>
          </label>
          <label class="field">
            <span class="field-label">练习范围</span>
            <select v-model="scope">
              <option value="all">全部题目</option>
              <option value="wrong" :disabled="wrongIds.length === 0">错题重练（{{ wrongIds.length }} 道）</option>
            </select>
          </label>
        </div>

        <div v-if="wrongIds.length > 0" class="wrong-tools">
          <span>本机已记录 {{ wrongIds.length }} 道错题，答对后会从错题中移除。</span>
          <button type="button" class="clear-wrong" @click="clearWrongIds">清空错题记录</button>
        </div>
        <p v-if="loadError" class="error-msg" role="alert">{{ loadError }}</p>

        <button type="button" class="btn-primary start-btn" @click="startQuiz()">开始刷题</button>
      </div>

      <p class="source-note">
        题目结构：464 道选择题 + 172 道填空题；其中 25 段听力音频、16 张配图来自原牌组。含听力或图片的题目会在题干中显示对应素材，听力原文在作答后可见。
      </p>
    </section>

    <!-- ── Quiz ──────────────────────────────────── -->
    <section v-else-if="step === STEP_QUIZ" class="quiz-wrap">
      <div class="quiz-top">
        <span class="mono quiz-count">{{ String(index + 1).padStart(2, '0') }} / {{ String(total).padStart(2, '0') }}</span>
        <div class="quiz-progress" role="progressbar" :aria-valuenow="Math.round(progressPercent)" aria-valuemin="0" aria-valuemax="100">
          <span :style="{ width: progressPercent + '%' }"></span>
        </div>
        <span class="mono quiz-cat">{{ current.category }}</span>
      </div>

      <div class="question-card" :data-qid="current.id" :data-type="current.type" :data-status="status">
        <p class="q-unit mono">{{ current.unit }}</p>

        <div v-if="current.image" class="q-media">
          <img :src="mediaUrl(current.image)" :alt="`语法题配图（${current.unit}）`" loading="lazy" />
        </div>

        <div v-if="current.audio" class="q-audio-box">
          <p class="audio-label mono">LISTENING</p>
          <audio :key="current.audio + index" controls preload="metadata" :src="mediaUrl(current.audio)"></audio>
          <p class="audio-tip">先听录音，再作答；录音可以反复播放。</p>
        </div>

        <p class="rubric">{{ current.rubric }}</p>

        <div class="prompt-text" :class="{ compact: promptParts.before.length + promptParts.after.length > 90 }">
          <span class="prompt-before">{{ promptParts.before }}</span>
          <template v-if="current.type === 'input'">
            <input
              v-if="status === 'answering'"
              ref="inputEl"
              v-model="typed"
              class="blank-input"
              :style="{ width: inputWidth }"
              type="text"
              inputmode="latin"
              autocomplete="off"
              autocapitalize="off"
              autocorrect="off"
              spellcheck="false"
              placeholder="…"
              aria-label="填空答案"
              @keydown.enter.prevent="submitTyped"
            />
            <span v-else class="blank-answer" :class="status">{{ primaryAnswer }}</span>
          </template>
          <template v-else>
            <span class="blank-answer" :class="status">{{ status === 'answering' ? '______' : primaryAnswer }}</span>
          </template>
          <span class="prompt-after">{{ promptParts.after }}</span>
        </div>

        <div v-if="current.type === 'choice'" class="options-grid" :class="{ long: isLongOptions, dense: isDenseOptions }">
          <button
            v-for="opt in current.options"
            :key="opt"
            type="button"
            class="option-btn"
            :class="optionClass(opt)"
            :disabled="status !== 'answering'"
            @click="chooseOption(opt)"
          >{{ opt }}</button>
        </div>

        <div class="action-row">
          <template v-if="status === 'answering'">
            <button v-if="current.type === 'input'" type="button" class="btn-primary submit-btn" :disabled="!typed.trim()" @click="submitTyped">提交答案</button>
            <button type="button" class="btn-quiet" @click="giveUp">不会，看答案</button>
          </template>
          <button v-else ref="nextBtn" type="button" class="btn-primary next-btn" @click="nextQuestion">{{ isLast ? '查看结果' : '下一题 →' }}</button>
        </div>

        <div v-if="status !== 'answering'" class="feedback" :class="status">
          <p class="feedback-title">{{ status === 'correct' ? '回答正确 ✓' : '回答错误，看看正确答案' }}</p>
          <p v-if="status === 'wrong'" class="feedback-answer">
            正确答案：<strong>{{ primaryAnswer }}</strong>
            <span v-if="current.type === 'input' && typed.trim()" class="your-answer">你的答案：{{ typed.trim() }}</span>
          </p>
          <div class="full-sentence">
            <span class="full-label mono">完整句子</span>
            <p>{{ current.full }}</p>
          </div>
          <details v-if="current.audioText" class="transcript">
            <summary>查看听力原文</summary>
            <p>{{ current.audioText }}</p>
          </details>
        </div>
      </div>
    </section>

    <!-- ── Result ────────────────────────────────── -->
    <section v-else class="result-wrap">
      <div class="result-card">
        <p class="page-kicker mono">PRACTICE COMPLETE</p>
        <div class="score-line">
          <span class="score-big">{{ score }}</span>
          <span class="score-total">/ {{ total }}</span>
        </div>
        <p class="score-caption">
          答对 {{ score }} 题，正确率 {{ accuracy }}%
          <template v-if="wrongResults.length">，还有 {{ wrongResults.length }} 道题值得再看一眼。</template>
          <template v-else>，全部回答正确！</template>
        </p>

        <div v-if="wrongResults.length" class="wrong-review">
          <p class="review-title mono">本轮错题 · {{ wrongResults.length }}</p>
          <div v-for="r in wrongResults" :key="r.id" class="wrong-row">
            <p class="wrong-meta mono">{{ r.question.unit }}</p>
            <p class="wrong-rubric">{{ r.question.rubric }}</p>
            <p class="wrong-prompt">{{ filledPrompt(r.question) }}</p>
            <p class="wrong-answer-line">
              <span class="correct-tag">正确答案：{{ r.question.answers[0] }}</span>
              <span v-if="r.userAnswer" class="wrong-tag">你的答案：{{ r.userAnswer }}</span>
            </p>
          </div>
        </div>

        <div class="result-actions">
          <button type="button" class="btn-primary" @click="retrySame">再来一轮</button>
          <button v-if="wrongResults.length" type="button" class="btn-outline" @click="retryRoundWrong">只练本轮错题（{{ wrongResults.length }}）</button>
          <button type="button" class="btn-outline" @click="backToSetup">调整范围</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.grammar-page { max-width: 860px; margin: 0 auto; }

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
  max-width: 36em;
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
.setup-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 26px;
}
.s-stat {
  padding: 14px 12px;
  border-radius: 18px;
  background: var(--wash);
}
.s-num {
  display: block;
  font-size: 28px;
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -0.04em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.s-label {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.03em;
}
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

.wrong-tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 18px;
  padding: 11px 14px;
  border-radius: 14px;
  background: var(--wash);
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.6;
}
.clear-wrong {
  padding: 4px 10px;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--muted);
  font-size: 12px;
  border: 1px solid var(--rule);
}
.clear-wrong:hover { color: var(--danger); border-color: rgba(185, 56, 50, 0.3); transform: none; }
.error-msg { margin-bottom: 16px; color: var(--danger); font-size: 13.5px; }

.start-btn {
  width: 100%;
  padding: 14px 24px;
  border-radius: var(--radius-pill);
  font-size: 16px;
  font-weight: 600;
}
.source-note {
  margin: 18px auto 0;
  max-width: 40em;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.8;
  text-align: center;
}

/* ── Quiz ──────────────────────────────────────────── */
.quiz-top {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}
.quiz-count { color: var(--muted); font-size: 12px; letter-spacing: 0.04em; white-space: nowrap; }
.quiz-cat { color: var(--muted); font-size: 11px; letter-spacing: 0.02em; white-space: nowrap; max-width: 40%; overflow: hidden; text-overflow: ellipsis; }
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

.question-card {
  padding: clamp(24px, 4vw, 40px);
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: 28px;
  box-shadow: var(--shadow-soft);
}
.q-unit {
  margin-bottom: 16px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.04em;
  line-height: 1.6;
}

.q-media { margin-bottom: 20px; text-align: center; }
.q-media img {
  max-width: 100%;
  max-height: 280px;
  border-radius: 16px;
  border: 1px solid var(--rule);
  object-fit: contain;
  background: var(--wash);
}

.q-audio-box {
  margin-bottom: 20px;
  padding: 16px;
  border-radius: 18px;
  background: var(--wash);
  text-align: center;
}
.audio-label { margin-bottom: 10px; color: var(--muted); font-size: 10.5px; letter-spacing: 0.08em; }
.q-audio-box audio { width: 100%; max-width: 420px; height: 40px; }
.audio-tip { margin-top: 8px; color: var(--muted); font-size: 12px; }

.rubric {
  margin-bottom: 14px;
  color: var(--ink);
  font-size: 14.5px;
  font-weight: 600;
  line-height: 1.6;
  letter-spacing: -0.005em;
}

.prompt-text {
  color: var(--ink-soft);
  font-size: clamp(18px, 2.2vw, 22px);
  line-height: 1.95;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.prompt-text.compact { font-size: clamp(16.5px, 1.9vw, 19px); line-height: 1.9; }

.blank-input {
  display: inline;
  width: auto;
  max-width: 100%;
  margin: 0 4px;
  padding: 2px 8px;
  font-family: var(--font-mono);
  font-size: 0.92em;
  font-weight: 500;
  line-height: 1.4;
  text-align: center;
  color: var(--ink);
  background: var(--wash);
  border: 1.5px solid var(--rule);
  border-radius: 10px;
  vertical-align: baseline;
}
.blank-input::placeholder { color: var(--faint); font-size: 0.8em; }
.blank-input:focus {
  outline: none;
  border-color: var(--ink);
  background: var(--canvas);
  box-shadow: 0 0 0 4px rgba(22, 22, 21, 0.07);
}
.blank-answer {
  display: inline;
  padding: 1px 8px;
  margin: 0 2px;
  border-radius: 8px;
  border-bottom: 2px solid var(--ink);
  font-weight: 600;
  color: var(--ink);
  background: var(--wash);
}
.blank-answer.correct { color: var(--success); border-color: var(--success); background: rgba(31, 122, 85, 0.08); }
.blank-answer.wrong { color: var(--danger); border-color: var(--danger); background: rgba(185, 56, 50, 0.07); }

.options-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  margin-top: 24px;
}
.options-grid.dense { grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); }
.options-grid.long { grid-template-columns: minmax(0, 1fr); }

.option-btn {
  padding: 12px 14px;
  border: 1.5px solid var(--rule);
  border-radius: 14px;
  background: var(--canvas);
  color: var(--ink);
  font-size: 15px;
  font-weight: 500;
  line-height: 1.5;
  text-align: center;
  white-space: normal;
  overflow-wrap: anywhere;
  transition: border-color 0.18s var(--ease-out), background-color 0.18s var(--ease-out), color 0.18s var(--ease-out);
}
.options-grid.long .option-btn { text-align: left; }
.option-btn:hover:not(:disabled) { border-color: var(--ink); background: var(--wash); transform: none; }
.option-btn.selected { border-color: var(--ink); background: var(--wash); }
.option-btn.correct {
  border-color: var(--success);
  background: rgba(31, 122, 85, 0.08);
  color: var(--success);
  font-weight: 600;
  opacity: 1;
}
.option-btn.wrong {
  border-color: var(--danger);
  background: rgba(185, 56, 50, 0.07);
  color: var(--danger);
  opacity: 1;
}
.option-btn.dim { opacity: 0.5; }
.option-btn:disabled { cursor: default; transform: none; }

.action-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 22px;
}
.action-row button {
  min-width: 116px;
  padding: 11px 22px;
  border-radius: var(--radius-pill);
  font-size: 14px;
  font-weight: 600;
}
.btn-quiet {
  background: transparent;
  color: var(--muted);
  padding-left: 10px;
  padding-right: 10px;
  font-weight: 500 !important;
}
.btn-quiet:hover:not(:disabled) { color: var(--ink); background: rgba(22, 22, 21, 0.05); transform: none; }

.feedback {
  margin-top: 24px;
  padding-top: 22px;
  border-top: 1px solid var(--rule);
}
.feedback-title { margin-bottom: 10px; font-size: 14.5px; font-weight: 600; }
.feedback.correct .feedback-title { color: var(--success); }
.feedback.wrong .feedback-title { color: var(--danger); }
.feedback-answer {
  margin-bottom: 14px;
  color: var(--ink-soft);
  font-size: 14.5px;
  line-height: 1.7;
}
.feedback-answer strong { color: var(--ink); font-weight: 600; }
.your-answer { margin-left: 12px; color: var(--danger); font-size: 13px; }

.full-sentence {
  padding: 14px 16px;
  border-radius: 16px;
  background: var(--wash);
}
.full-label {
  display: block;
  margin-bottom: 6px;
  color: var(--muted);
  font-size: 10.5px;
  letter-spacing: 0.05em;
}
.full-sentence p {
  color: var(--ink-soft);
  font-size: 15px;
  line-height: 1.8;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.transcript {
  margin-top: 12px;
  padding: 12px 16px;
  border-radius: 16px;
  background: var(--canvas);
  border: 1px solid var(--rule);
}
.transcript summary {
  cursor: pointer;
  color: var(--accent-ink);
  font-size: 13px;
  font-weight: 500;
  list-style-position: inside;
}
.transcript p {
  margin-top: 10px;
  color: var(--ink-soft);
  font-size: 13.5px;
  line-height: 1.8;
  white-space: pre-line;
  max-height: 280px;
  overflow-y: auto;
}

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
.wrong-review {
  margin: 22px 0 4px;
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
  padding: 16px;
  margin-bottom: 10px;
  border-radius: 18px;
  background: var(--wash);
}
.wrong-meta { margin-bottom: 4px; color: var(--muted); font-size: 10px; letter-spacing: 0.03em; }
.wrong-rubric { margin-bottom: 8px; color: var(--ink); font-size: 13px; font-weight: 600; line-height: 1.6; }
.wrong-prompt {
  color: var(--ink-soft);
  font-size: 15px;
  line-height: 1.85;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.wrong-answer-line {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin-top: 8px;
  font-size: 13px;
  line-height: 1.6;
}
.correct-tag { color: var(--success); font-weight: 600; }
.wrong-tag { color: var(--danger); }

.result-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 26px;
}
.result-actions button {
  min-width: 128px;
  padding: 12px 22px;
  border-radius: var(--radius-pill);
  font-size: 14px;
  font-weight: 600;
}

@media (max-width: 640px) {
  .page-head h2 { font-size: 34px; }
  .page-lede { font-size: 15px; }
  .setup-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .setup-fields { grid-template-columns: minmax(0, 1fr); }
  .question-card { border-radius: 26px; }
  .result-card { border-radius: 26px; }
  .quiz-cat { display: none; }
  .action-row button { min-width: 100px; }
  .result-actions button { flex: 1 1 140px; }
}

@media (prefers-reduced-motion: reduce) {
  .quiz-progress span { transition: none; }
}
</style>
