
<script setup lang="ts">
import { onMounted, provide, ref, watch } from 'vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import {
  backendMonitorKey,
  useBackendStatus,
} from '@/composables/useBackendStatus'

const backendMonitor = useBackendStatus()

provide(backendMonitorKey, backendMonitor)

type Theme = 'dark' | 'light'

const theme = ref<Theme>('dark')

onMounted(() => {
  const savedTheme = localStorage.getItem('root-ai-theme')

  if (savedTheme === 'dark' || savedTheme === 'light') {
    theme.value = savedTheme
  }
})

watch(
  theme,
  (value) => {
    document.documentElement.dataset.theme = value
    document.documentElement.style.colorScheme = value
    localStorage.setItem('root-ai-theme', value)
  },
  { immediate: true },
)

function toggleTheme(): void {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
}
</script>

<template>
  <div class="app-shell">
    <AppSidebar />

    <main class="main-area">
      <AppHeader
        :theme="theme"
        @toggle-theme="toggleTheme"
      />

      <div class="page-content">
        <RouterView />
      </div>
    </main>
  </div>
</template>
