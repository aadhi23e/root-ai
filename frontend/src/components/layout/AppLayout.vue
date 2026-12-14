<script setup lang="ts">
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import { useTheme } from '@/composables/useTheme'

const { theme, toggleTheme } = useTheme()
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