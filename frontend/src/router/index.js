import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('../views/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('../views/AuthView.vue') },
  { path: '/register', name: 'register', component: () => import('../views/AuthView.vue') },
  { path: '/words', name: 'words', component: () => import('../views/WordListView.vue'), meta: { requiresAuth: true } },
  { path: '/flashcard', name: 'flashcard', component: () => import('../views/FlashcardView.vue'), meta: { requiresAuth: true } },
  { path: '/dictation', name: 'dictation', component: () => import('../views/DictationView.vue') },
  { path: '/stories', name: 'stories', component: () => import('../views/StoriesView.vue') },
  { path: '/grammar', name: 'grammar', component: () => import('../views/GrammarView.vue') },
  { path: '/quiz', name: 'quiz', component: () => import('../views/QuizView.vue'), meta: { requiresAuth: true } },
  { path: '/profile', name: 'profile', component: () => import('../views/ProfileView.vue'), meta: { requiresAuth: true } },
  { path: '/wrong-answers', name: 'wrong-answers', component: () => import('../views/WrongAnswerBookView.vue'), meta: { requiresAuth: true } },
  { path: '/favorites', name: 'favorites', component: () => import('../views/FavoritesView.vue'), meta: { requiresAuth: true } },
  { path: '/exam', name: 'exam', component: () => import('../views/ExamView.vue'), meta: { requiresAuth: true } },
  { path: '/real-exams', name: 'real-exams', component: () => import('../views/RealExamView.vue'), meta: { requiresAuth: true } },
  { path: '/leaderboard', name: 'leaderboard', component: () => import('../views/LeaderboardView.vue'), meta: { requiresAuth: true } },
  { path: '/admin', name: 'admin', component: () => import('../views/AdminView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  if (to.meta.requiresAuth) {
    const token = localStorage.getItem('token')
    if (!token) return '/login'
  }
})

export default router
