<script setup>
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'
import { useLevel } from '../composables/useLevel'

const auth = useAuthStore()
const router = useRouter()
const { level, setLevel } = useLevel()

function handleLogout() {
  auth.logout()
  router.push('/')
}

const desktopItems = [
  { to: '/words', label: '词汇表' },
  { to: '/flashcard', label: '闪卡' },
  { to: '/dictation', label: '听写' },
  { to: '/stories', label: '故事' },
  { to: '/grammar', label: '语法' },
  { to: '/quiz', label: '测验' },
  { to: '/wrong-answers', label: '错题本' },
  { to: '/favorites', label: '收藏库' },
  { to: '/real-exams', label: '真题库' },
  { to: '/exam', label: '模拟测试' },
  { to: '/leaderboard', label: '排行榜' },
  { to: '/profile', label: '我的' },
]

const mobileItems = [
  { to: '/words', label: '词汇' },
  { to: '/flashcard', label: '闪卡' },
  { to: '/dictation', label: '听写' },
  { to: '/stories', label: '故事' },
  { to: '/grammar', label: '语法' },
  { to: '/quiz', label: '测验' },
  { to: '/real-exams', label: '真题' },
  { to: '/exam', label: '模拟' },
  { to: '/profile', label: '我的' },
]
</script>

<template>
  <header class="site-header">
    <div class="header-inner">
      <router-link to="/" class="brand" aria-label="CET 词汇学习首页">
        <span class="brand-mark mono" aria-hidden="true">Aa</span>
        <span class="brand-name">CET 词汇</span>
      </router-link>

      <div class="level-switch" role="group" aria-label="选择考试级别">
        <button
          type="button"
          :class="{ active: level === 'cet4' }"
          :aria-pressed="level === 'cet4'"
          @click="setLevel('cet4')"
        >四级</button>
        <button
          type="button"
          :class="{ active: level === 'cet6' }"
          :aria-pressed="level === 'cet6'"
          @click="setLevel('cet6')"
        >六级</button>
      </div>

      <nav v-if="auth.isLoggedIn" class="desktop-nav" aria-label="主导航">
        <router-link v-for="item in desktopItems" :key="item.to" :to="item.to">{{ item.label }}</router-link>
      </nav>

      <div class="header-auth">
        <template v-if="auth.isLoggedIn">
          <span class="user-chip" :title="auth.user?.username">{{ auth.user?.username }}</span>
          <button type="button" class="logout-btn" @click="handleLogout">退出</button>
        </template>
        <template v-else>
          <router-link to="/login" class="login-link">登录</router-link>
          <router-link to="/register" class="register-btn">开始学习</router-link>
        </template>
      </div>
    </div>
  </header>

  <nav class="mobile-tabbar" v-if="auth.isLoggedIn" aria-label="移动端导航">
    <router-link v-for="item in mobileItems" :key="item.to" :to="item.to" class="tab-item">
      <span class="tab-dot" aria-hidden="true"></span>
      {{ item.label }}
    </router-link>
  </nav>
</template>

<style scoped>
.site-header {
  position: sticky;
  top: 12px;
  z-index: 40;
  width: 100%;
  max-width: 1120px;
  margin: 12px auto 0;
  padding: 0 24px;
}

.header-inner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px 8px 12px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid var(--rule);
  border-radius: var(--radius-pill);
  box-shadow: 0 10px 30px rgba(22, 22, 21, 0.06);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  flex-shrink: 0;
  color: var(--ink);
  text-decoration: none;
}
.brand:hover { color: var(--ink); }

.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 10px;
  background: var(--ink);
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: -0.04em;
}

.brand-name {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.02em;
  white-space: nowrap;
}

.level-switch {
  display: inline-flex;
  flex-shrink: 0;
  gap: 2px;
  padding: 3px;
  background: var(--wash);
  border: 1px solid var(--rule);
  border-radius: var(--radius-pill);
}
.level-switch button {
  padding: 5px 12px;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--muted);
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
}
.level-switch button:hover { color: var(--ink); transform: none; background: transparent; }
.level-switch button.active {
  background: var(--ink);
  color: #ffffff;
  font-weight: 600;
}
.level-switch button.active:hover { background: var(--ink); color: #ffffff; }

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 1px;
  flex: 1;
  min-width: 0;
  overflow: hidden;
}
.desktop-nav a {
  flex-shrink: 0;
  padding: 7px 8px;
  border-radius: var(--radius-pill);
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  transition: color 0.18s var(--ease-out), background-color 0.18s var(--ease-out);
}
.desktop-nav a:hover { color: var(--ink); background: var(--wash); }
.desktop-nav a.router-link-active { color: var(--ink); background: var(--chip); font-weight: 600; }

.header-auth {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  margin-left: auto;
}
.user-chip {
  max-width: 84px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--muted);
}
.logout-btn {
  padding: 6px 12px;
  border: 1px solid var(--rule);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--muted);
  font-size: 12px;
}
.logout-btn:hover { color: var(--danger); border-color: rgba(185, 56, 50, 0.35); background: rgba(185, 56, 50, 0.05); transform: none; }

.login-link {
  padding: 6px 10px;
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
}
.login-link:hover { color: var(--ink); }

.register-btn {
  padding: 8px 16px;
  border-radius: var(--radius-pill);
  background: var(--ink);
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  transition: background-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}
.register-btn:hover { background: var(--ink-soft); color: #ffffff; transform: translateY(-1px); }

/* Mobile tab bar */
.mobile-tabbar { display: none; }

@media (max-width: 1060px) {
  .desktop-nav a { padding: 7px 6px; font-size: 12px; }
  .user-chip { display: none; }
}

@media (max-width: 1024px) {
  .site-header {
    top: 0;
    margin: 0;
    padding: 0;
    max-width: none;
  }
  .header-inner {
    border-radius: 0;
    border-left: none;
    border-right: none;
    border-top: none;
    padding: 10px 16px;
    background: rgba(255, 255, 255, 0.92);
    box-shadow: none;
  }
  .desktop-nav { display: none; }
  .brand-name { font-size: 15px; }
  .header-auth { margin-left: auto; }

  .mobile-tabbar {
    display: flex;
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 40;
    padding-bottom: env(safe-area-inset-bottom);
    background: rgba(255, 255, 255, 0.94);
    border-top: 1px solid var(--rule);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
  }
  .tab-item {
    position: relative;
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    padding: 10px 1px 9px;
    color: var(--muted);
    font-size: 11px;
    font-weight: 500;
    white-space: nowrap;
  }
  .tab-item:hover { color: var(--ink); }
  .tab-dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: transparent;
    transition: background-color 0.18s var(--ease-out), transform 0.18s var(--ease-out);
  }
  .tab-item.router-link-active { color: var(--ink); font-weight: 600; }
  .tab-item.router-link-active .tab-dot { background: var(--ink); transform: scale(1.2); }
}

@media (max-width: 380px) {
  .header-inner { gap: 8px; padding: 8px 12px; }
  .brand-name { display: none; }
  .register-btn { padding: 7px 12px; font-size: 12px; }
}
</style>
