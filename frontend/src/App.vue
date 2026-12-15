<script setup lang="ts">
import { provide } from 'vue'
import BackendUnavailable from '@/components/common/BackendUnavailable.vue'
import {
  backendMonitorKey,
  useBackendStatus,
} from '@/composables/useBackendStatus'

const backendMonitor = useBackendStatus()

provide(backendMonitorKey, backendMonitor)
</script>

<template>
  <div class="min-h-screen bg-[var(--background)]">
    <BackendUnavailable />

    <RouterView />
  </div>
</template>