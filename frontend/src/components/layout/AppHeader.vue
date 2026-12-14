
<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Moon, Sun } from 'lucide-vue-next'
import ConnectionStatus from '@/components/common/ConnectionStatus.vue'
import { useSharedBackendMonitor } from '@/composables/useBackendStatus'

defineProps<{
  theme: 'dark' | 'light'
}>()

const emit = defineEmits<{
  toggleTheme: []
}>()

const route = useRoute()
const monitor = useSharedBackendMonitor()

const pageTitle = computed(
  () => (route.meta.title as string | undefined) ?? 'Workspace',
)
</script>

<template>
  <header class="app-header">
    <div class="min-w-0">
      <p class="text-[11px] subtle">ROOT AI WORKSPACE</p>
      <h2 class="mt-1 truncate text-sm font-semibold">{{ pageTitle }}</h2>
    </div>

    <div class="flex items-center gap-4">
      <ConnectionStatus :status="monitor.status.value" />

      <div class="h-6 w-px bg-[var(--border)]" />

      <button
        class="secondary-button !h-9 !min-h-9 !w-9 !p-0"
        :aria-label="theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
        title="Toggle theme"
        @click="emit('toggleTheme')"
      >
        <Sun v-if="theme === 'dark'" :size="16" />
        <Moon v-else :size="16" />
      </button>
    </div>
  </header>
</template>
