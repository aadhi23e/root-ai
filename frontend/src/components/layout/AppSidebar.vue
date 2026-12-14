<script setup lang="ts">
import {
  LogOut,
  MessageSquare,
  Plus,
  Settings,
  Sprout,
} from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

const router = useRouter()
const auth = useAuth()

async function logout(): Promise<void> {
  auth.logout()
  await router.replace('/login')
}
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-brand">
      <div class="brand-mark">
        <Sprout :size="23" />
      </div>

      <div class="brand-text min-w-0">
        <h1 class="text-base font-semibold tracking-tight">
          Root AI
        </h1>
        <p class="text-[10px] subtle">
          Intelligence, grounded at the root.
        </p>
      </div>
    </div>

    <nav class="sidebar-navigation">
      <section>
        <p class="sidebar-section-label">
          WORKSPACE
        </p>

        <RouterLink
          to="/chat"
          class="new-chat-button"
        >
          <Plus :size="17" />
          <span class="nav-label">New chat</span>
        </RouterLink>

        <RouterLink
          to="/chat"
          class="nav-link"
        >
          <MessageSquare :size="17" />
          <span class="nav-label">Conversations</span>
        </RouterLink>
      </section>

      <section class="mt-8">
        <p class="sidebar-section-label">
          PREFERENCES
        </p>

        <RouterLink
          to="/settings"
          class="nav-link"
        >
          <Settings :size="17" />
          <span class="nav-label">Settings</span>
        </RouterLink>
      </section>
    </nav>

    <div class="sidebar-footer">
      <div class="sidebar-user">
        <div class="user-avatar">
          {{ auth.user.value?.display_name?.charAt(0).toUpperCase() ?? 'U' }}
        </div>

        <div class="sidebar-footer-text min-w-0 flex-1">
          <p class="truncate text-xs font-semibold">
            {{ auth.user.value?.display_name ?? 'Root AI User' }}
          </p>
          <p class="truncate text-[10px] subtle">
            {{ auth.user.value?.email ?? 'Account' }}
          </p>
        </div>

        <button
          class="icon-button !h-8 !w-8"
          title="Sign out"
          aria-label="Sign out"
          @click="logout"
        >
          <LogOut :size="15" />
        </button>
      </div>
    </div>
  </aside>
</template>