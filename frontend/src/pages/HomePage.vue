
<script setup lang="ts">
import {
  ArrowRight,
  Bot,
  Database,
  FolderOpen,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from 'lucide-vue-next'
import { useSharedBackendMonitor } from '@/composables/useBackendStatus'

const monitor = useSharedBackendMonitor()

const plannedFeatures = [
  {
    title: 'AI Conversations',
    description: 'Chat with local and remote language models.',
    icon: Bot,
    version: 'v0.1.0',
  },
  {
    title: 'Context Management',
    description: 'Manage conversation context and token usage.',
    icon: Database,
    version: 'v0.7.0',
  },
  {
    title: 'Projects & Files',
    description: 'Organize documents, conversations and projects.',
    icon: FolderOpen,
    version: 'v0.6.0',
  },
  {
    title: 'Extensible AI Tools',
    description: 'Connect additional tools and AI capabilities.',
    icon: Sparkles,
    version: 'Post v1.0',
  },
]
</script>

<template>
  <div class="space-y-8">
    <section>
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p class="mb-2 text-xs font-medium uppercase tracking-[0.15em] text-[var(--accent)]">
            Intelligence, grounded at the root.
          </p>

          <h1 class="text-3xl font-semibold tracking-tight">
            Welcome to Root AI
          </h1>

          <p class="mt-3 max-w-xl text-sm leading-6 muted">
            A modular workspace for AI conversations, knowledge and productivity.
            Build your workflow with intelligence under your control.
          </p>
        </div>

        <div class="brand-mark !h-12 !w-12 !rounded-xl">
          <Sparkles :size="24" />
        </div>
      </div>
    </section>

    <section class="grid gap-4 sm:grid-cols-2">
      <article class="surface-card p-5">
        <div class="flex items-center justify-between">
          <p class="text-xs font-medium muted">
            Backend connection
          </p>
          <span
            class="status-dot"
            :class="monitor.status.value"
          />
        </div>

        <div class="mt-4 flex items-center gap-3">
          <div class="brand-mark">
            <ShieldCheck :size="20" />
          </div>

          <div>
            <h3 class="text-lg font-semibold">
              {{
                monitor.status.value === 'online'
                  ? 'Connected'
                  : monitor.status.value === 'offline'
                    ? 'Disconnected'
                    : 'Checking...'
              }}
            </h3>
            <p class="mt-1 text-xs muted">
              {{
                monitor.status.value === 'online'
                  ? 'Your backend API is responding.'
                  : monitor.status.value === 'offline'
                    ? 'The backend is currently unreachable.'
                    : 'Checking the backend availability.'
              }}
            </p>
          </div>
        </div>

        <div
          v-if="monitor.error.value"
          class="mt-4 rounded-lg border border-red-400/20 bg-red-400/5 p-3 text-xs text-red-400"
        >
          {{ monitor.error.value }}
        </div>

        <button
          class="secondary-button mt-5 w-full"
          :disabled="monitor.status.value === 'checking'"
          @click="monitor.checkConnection"
        >
          <RefreshCw
            :size="14"
            :class="{ 'animate-spin': monitor.status.value === 'checking' }"
          />
          Check connection
        </button>
      </article>

      <article class="surface-card p-5">
        <p class="text-xs font-medium muted">
          Application information
        </p>

        <div class="mt-4 space-y-4">
          <div class="flex items-center justify-between gap-4">
            <span class="text-sm muted">Application</span>
            <span class="text-sm font-medium">Root AI</span>
          </div>

          <div class="flex items-center justify-between gap-4">
            <span class="text-sm muted">Frontend version</span>
            <span class="text-sm font-medium">0.0.1</span>
          </div>

          <div class="flex items-center justify-between gap-4">
            <span class="text-sm muted">Backend version</span>
            <span class="text-sm font-medium">
              {{ monitor.health.value?.version ?? 'Unavailable' }}
            </span>
          </div>

          <div class="flex items-center justify-between gap-4">
            <span class="text-sm muted">Environment</span>
            <span class="text-sm font-medium">
              {{ monitor.health.value?.environment ?? 'Unknown' }}
            </span>
          </div>
        </div>
      </article>
    </section>

    <section>
      <div class="mb-4 flex items-center justify-between gap-4">
        <div>
          <h2 class="text-lg font-semibold">
            Workspace roadmap
          </h2>
          <p class="mt-1 text-xs muted">
            Capabilities planned for upcoming releases.
          </p>
        </div>

        <span class="rounded-md border border-[var(--border)] px-2.5 py-1 text-[10px] font-medium muted">
          In development
        </span>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <article
          v-for="feature in plannedFeatures"
          :key="feature.title"
          class="surface-card flex items-start gap-4 p-4 transition-colors hover:border-[var(--accent-strong)]"
        >
          <div class="brand-mark !h-10 !w-10 !shrink-0">
            <component
              :is="feature.icon"
              :size="19"
            />
          </div>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h3 class="text-sm font-semibold">
                {{ feature.title }}
              </h3>
              <span class="text-[10px] subtle">{{ feature.version }}</span>
            </div>

            <p class="mt-2 text-xs leading-5 muted">
              {{ feature.description }}
            </p>
          </div>
        </article>
      </div>
    </section>

    <section class="surface-card flex flex-wrap items-center justify-between gap-4 p-5">
      <div>
        <h2 class="text-sm font-semibold">
          A workspace built to grow
        </h2>
        <p class="mt-1 text-xs muted">
          Root AI is currently at its application foundation milestone.
        </p>
      </div>

      <RouterLink
        to="/settings"
        class="inline-flex items-center gap-2 text-xs font-medium text-[var(--accent)] hover:underline"
      >
        View settings
        <ArrowRight :size="14" />
      </RouterLink>
    </section>
  </div>
</template>
