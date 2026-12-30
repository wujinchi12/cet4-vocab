import { ref } from 'vue'

export function useSpeech() {
  const speaking = ref(false)
  const supported = ref(typeof window !== 'undefined' && 'speechSynthesis' in window)

  function pickVoice(lang) {
    try {
      const voices = window.speechSynthesis.getVoices() || []
      if (!voices.length) return null
      const lower = lang.toLowerCase()
      const prefix = lower.split('-')[0]
      return voices.find((v) => (v.lang || '').toLowerCase() === lower)
        || voices.find((v) => (v.lang || '').toLowerCase().startsWith(prefix + '-'))
        || voices.find((v) => (v.lang || '').toLowerCase() === prefix)
        || null
    } catch {
      return null
    }
  }

  /**
   * Speak text with the browser's speech synthesis.
   * @param {string} text
   * @param {string} lang BCP-47 language tag, e.g. 'en-US' or 'zh-CN'
   * @param {number} rate 0.1–10, default 0.85 (dictation passes 0.9 / 0.55)
   */
  function speak(text, lang = 'en-US', rate = 0.85) {
    if (!supported.value || !text) return
    try {
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.lang = lang
      utterance.rate = rate
      utterance.pitch = 1
      const voice = pickVoice(lang)
      if (voice) utterance.voice = voice
      speaking.value = true
      utterance.onend = () => { speaking.value = false }
      utterance.onerror = () => { speaking.value = false }
      window.speechSynthesis.speak(utterance)
    } catch {
      speaking.value = false
    }
  }

  function cancel() {
    if (!supported.value) return
    try { window.speechSynthesis.cancel() } catch { /* ignore */ }
    speaking.value = false
  }

  return { speak, speaking, supported, cancel }
}
