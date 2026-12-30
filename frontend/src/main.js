import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './style.css'

// Older builds cached every GET /api/* response (including authenticated
// progress/favourites) in this runtime cache.  Purge it on boot so those
// responses cannot be read back on a shared device after the fix ships.
if ('caches' in window) {
  window.caches.delete('api-cache').catch(() => {})
}

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
