
<script setup lang="ts">
import {
  Activity,
  FolderOpen,
  MessageSquare,
  Settings,
  Sprout,
} from 'lucide-vue-next'

const navigation = [
  {
    label: 'Overview',
    path: '/',
    icon: Activity,
  },
  {
    label: 'Conversations',
    path: '/conversations',
    icon: MessageSquare,
    disabled: true,
  },
  {
    label: 'Projects',
    path: '/projects',
    icon: FolderOpen,
    disabled: true,
  },
  {
    label: 'Settings',
    path: '/settings',
    icon: Settings,
  },
]
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-brand flex items-center gap-3 border-b border-[var(--border)] px-5 py-5">
      <div class="brand-mark">
        <Sprout :size="22" />
      </div>

      <div class="brand-text min-w-0">
        <h1 class="text-base font-semibold tracking-tight">Root AI</h1>
        <p class="text-[11px] subtle">Your AI workspace</p>
      </div>
    </div>

    <nav class="sidebar-navigation flex-1 space-y-7 px-4 py-6">
      <section>
        <p class="sidebar-section-label mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.16em] subtle">
          Workspace
        </p>

        <div class="space-y-1">
          <template v-for="item in navigation" :key="item.path">
            <RouterLink
              v-if="!item.disabled"
              :to="item.path"
              class="nav-link"
              :aria-label="item.label"
            >
              <component :is="item.icon" :size="17" />
              <span class="nav-label text-[13px]">{{ item.label }}</span>
            </RouterLink>

            <div
              v-else
              class="nav-link cursor-not-allowed opacity-40"
              :title="`${item.label} will be available in a future release`"
              :aria-label="`${item.label}, coming soon`"
            >
              <component :is="item.icon" :size="17" />
              <span class="nav-label text-[13px]">{{ item.label }}</span>
              <span class="nav-label ml-auto text-[9px] subtle">Soon</span>
            </div>
          </template>
        </div>
      </section>
    </nav>

    <div class="sidebar-footer border-t border-[var(--border)] p-4">
      <div class="flex items-center gap-3 rounded-lg bg-[var(--surface-raised)] p-3">
        <div class="brand-mark !h-8 !w-8 !rounded-lg">
          <Sprout :size="17" />
        </div>

        <div class="sidebar-footer-text min-w-0">
          <p class="text-xs font-medium">Root AI</p>
          <p class="text-[10px] subtle">Version 0.0.1</p>
        </div>
      </div>
    </div>
  </aside>
</template>
