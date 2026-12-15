
<script setup lang="ts">
import { Server, SlidersHorizontal } from 'lucide-vue-next'
import { useSharedBackendMonitor } from '@/composables/useBackendStatus'
import ConnectionStatus from '@/components/common/ConnectionStatus.vue'
import { api } from '@/services/api'

const monitor = useSharedBackendMonitor()
</script>

<template>
  <div class="max-w-3xl space-y-7">
    <section>
      <h1 class="text-2xl font-semibold tracking-tight">
        Settings
      </h1>
      <p class="mt-2 text-sm muted">
        Application configuration and service connection information.
      </p>
    </section>

    <section class="surface-card overflow-hidden">
      <div class="flex items-center gap-3 border-b border-[var(--border)] p-5">
        <div class="brand-mark">
          <Server :size="19" />
        </div>

        <div>
          <h2 class="text-sm font-semibold">
            Backend connection
          </h2>
          <p class="mt-1 text-xs muted">
            FastAPI service configuration
          </p>
        </div>
      </div>

      <div class="space-y-5 p-5">
        <div>
          <label class="mb-2 block text-xs font-medium muted">
            API base URL
          </label>

          <div class="rounded-lg border border-[var(--border)] bg-[var(--surface-raised)] px-3 py-3 font-mono text-xs break-all">
            {{ api.getBaseUrl() }}
          </div>

          <p class="mt-2 text-[11px] leading-5 subtle">
            Configured using VITE_API_BASE_URL in the frontend environment.
            Restart the development server after changing your local .env file.
          </p>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--border)] p-4">
          <div>
            <p class="text-xs font-medium">
              Connection status
            </p>
            <div class="mt-2">
              <ConnectionStatus :status="monitor.status.value" />
            </div>
          </div>

          <button
            class="secondary-button"
            :disabled="monitor.status.value === 'checking'"
            @click="monitor.checkConnection"
          >
            <SlidersHorizontal :size="14" />
            Test connection
          </button>
        </div>

        <div
          v-if="monitor.lastChecked.value"
          class="text-[11px] subtle"
        >
          Last checked:
          {{ monitor.lastChecked.value.toLocaleString() }}
        </div>
      </div>
    </section>

    <section class="surface-card p-5">
      <h2 class="text-sm font-semibold">
        Environment configuration
      </h2>

      <div class="mt-4 space-y-3 text-xs">
        <div class="flex items-center justify-between gap-4">
          <span class="muted">Frontend environment</span>
          <span class="font-medium">Vite</span>
        </div>

        <div class="flex items-center justify-between gap-4">
          <span class="muted">Backend framework</span>
          <span class="font-medium">FastAPI</span>
        </div>

        <div class="flex items-center justify-between gap-4">
          <span class="muted">API version</span>
          <span class="font-medium">v1</span>
        </div>
      </div>
    </section>
  </div>
</template>
