<script setup lang="ts">
import { AlertTriangle, RefreshCw } from 'lucide-vue-next'
import { useSharedBackendMonitor } from '@/composables/useBackendStatus'

const monitor = useSharedBackendMonitor()
</script>

<template>
  <div
    v-if="monitor.status.value === 'offline'"
    class="backend-warning"
    role="alert"
  >
    <div class="flex min-w-0 items-center gap-3">
      <AlertTriangle
        :size="18"
        class="shrink-0"
      />

      <div class="min-w-0">
        <p class="text-sm font-semibold">
          Backend unavailable
        </p>

        <p class="mt-0.5 text-xs opacity-80">
          Root AI cannot reach the API. Start the backend and try again.
        </p>
      </div>
    </div>

    <button
      class="warning-retry"
      @click="monitor.checkConnection"
    >
      <RefreshCw :size="14" />
      Retry
    </button>
  </div>
</template>