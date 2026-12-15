
<script setup lang="ts">
import { computed } from 'vue'
import { AlertCircle, CheckCircle2, LoaderCircle } from 'lucide-vue-next'
import type { BackendConnectionStatus } from '@/types/api'

const props = defineProps<{
  status: BackendConnectionStatus
}>()

const label = computed(() => {
  const labels = {
    checking: 'Checking connection',
    online: 'Backend connected',
    offline: 'Backend disconnected',
  }

  return labels[props.status]
})

const StatusIcon = computed(() => {
  const icons = {
    checking: LoaderCircle,
    online: CheckCircle2,
    offline: AlertCircle,
  }

  return icons[props.status]
})
</script>

<template>
  <div
    class="inline-flex items-center gap-2 text-xs"
    :class="{
      'text-green-400': status === 'online',
      'text-red-400': status === 'offline',
      'muted': status === 'checking',
    }"
    role="status"
    aria-live="polite"
  >
    <component
      :is="StatusIcon"
      :size="15"
      :class="{ 'animate-spin': status === 'checking' }"
    />
    <span>{{ label }}</span>
  </div>
</template>
