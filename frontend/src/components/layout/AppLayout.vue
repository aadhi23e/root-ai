<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import { useTheme } from '@/composables/useTheme'

const { theme, toggleTheme } = useTheme()

const SIDEBAR_STORAGE_KEY = 'root-ai-sidebar-collapsed'

const isSidebarCollapsed = ref(false)

function toggleSidebar(): void {
  isSidebarCollapsed.value = !isSidebarCollapsed.value
}

onMounted(() => {
  isSidebarCollapsed.value =
    localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
})

watch(isSidebarCollapsed, (collapsed) => {
  localStorage.setItem(SIDEBAR_STORAGE_KEY, String(collapsed))
})
</script>

<template>
  <div
    class="app-shell min-h-screen overflow-hidden"
    :class="{ 'sidebar-collapsed': isSidebarCollapsed }"
  >
    <AppSidebar
      :collapsed="isSidebarCollapsed"
      @toggle="toggleSidebar"
    />

    <main class="main-area flex min-w-0 min-h-0 flex-1 flex-col overflow-hidden">
      <AppHeader
        :theme="theme"
        @toggle-theme="toggleTheme"
      />

      <div class="page-content flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <RouterView />
      </div>
    </main>
  </div>
</template>