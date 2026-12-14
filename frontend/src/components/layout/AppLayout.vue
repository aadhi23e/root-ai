
<script setup lang="ts">
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import { useTheme } from '@/composables/useTheme'

const { theme, toggleTheme } = useTheme()
</script>

<template>
  <div class="app-shell min-h-screen overflow-hidden">
    <AppSidebar />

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
