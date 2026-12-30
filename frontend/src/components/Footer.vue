<script setup>
import { ref } from 'vue'
import FeedbackModal from './FeedbackModal.vue'
import SupportModal from './SupportModal.vue'

const APP_VERSION = '2.5'
const showFeedback = ref(false)
const showSupport = ref(false)
</script>

<template>
  <footer class="site-footer">
    <div class="footer-inner">
      <p class="footer-brand">
        <span class="brand-dot" aria-hidden="true"></span>
        CET 词汇学习
        <span class="version mono">v{{ APP_VERSION }}</span>
        <span class="sep" aria-hidden="true">/</span>
        <span class="copyright">© 2026 吴瑾赤</span>
      </p>
      <div class="footer-actions">
        <button type="button" class="footer-btn" @click="showFeedback = true">提建议</button>
        <button type="button" class="footer-btn" @click="showSupport = true">支持作者</button>
      </div>
    </div>
  </footer>
  <FeedbackModal :visible="showFeedback" @close="showFeedback = false" />
  <SupportModal :visible="showSupport" @close="showSupport = false" />
</template>

<style scoped>
.site-footer {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 24px 28px;
}
.footer-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 22px;
  border-top: 1px solid var(--rule);
  color: var(--muted);
  font-size: 12px;
}
.footer-brand {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--muted);
}
.brand-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--glass);
}
.version {
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--wash);
  color: var(--muted);
  font-size: 10px;
}
.sep { color: var(--faint); }
.copyright { color: var(--muted); }
.footer-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}
.footer-btn {
  background: none;
  border: none;
  border-radius: 999px;
  color: var(--muted);
  padding: 5px 10px;
  font-size: 12px;
}
.footer-btn:hover { color: var(--ink); background: var(--wash); transform: none; }

@media (max-width: 640px) {
  .site-footer { padding: 0 16px 22px; }
  .footer-inner { flex-direction: column; align-items: flex-start; gap: 10px; }
}
</style>
