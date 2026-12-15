<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import {
  LogOut,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings,
  Sprout,
} from 'lucide-vue-next'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { useAuth } from '@/composables/useAuth'
import { api } from '@/services/api'
import type { Conversation } from '@/types/api'

defineProps<{
  collapsed: boolean
}>()

const emit = defineEmits<{
  toggle: []
}>()

const router = useRouter()
const route = useRoute()
const auth = useAuth()

const conversations = ref<Conversation[]>([])
const isLoadingConversations = ref(false)
const conversationError = ref('')

const activeConversationId = ref(
  typeof route.params.conversationId === 'string'
    ? route.params.conversationId
    : '',
)

async function loadConversations(): Promise<void> {
  isLoadingConversations.value = true
  conversationError.value = ''

  try {
    const result = await api.getConversations()
    conversations.value = result.items
  } catch (error) {
    conversationError.value = error instanceof Error
      ? error.message
      : 'Unable to load conversations.'
  } finally {
    isLoadingConversations.value = false
  }
}

async function logout(): Promise<void> {
  auth.logout()
  await router.replace({ name: 'login' })
}

function isActiveConversation(id: string): boolean {
  return activeConversationId.value === id
}

onMounted(() => {
  void loadConversations()
})

watch(
  () => route.fullPath,
  () => {
    activeConversationId.value =
      typeof route.params.conversationId === 'string'
        ? route.params.conversationId
        : ''

    void loadConversations()
  },
)
</script>

<template>
  <aside
    class="sidebar"
    :class="{ 'sidebar-collapsed': collapsed }"
  >
    <div class="sidebar-brand">
      <div class="brand-mark">
        <Sprout :size="23" />
      </div>

      <div
        v-if="!collapsed"
        class="brand-text min-w-0"
      >
        <h1 class="text-base font-semibold tracking-tight">
          Root AI
        </h1>

        <p class="text-[10px] subtle">
          Intelligence, grounded at the root.
        </p>
      </div>

      <button
        class="sidebar-toggle icon-button"
        type="button"
        :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :aria-expanded="!collapsed"
        @click="emit('toggle')"
      >
        <PanelLeftOpen
          v-if="collapsed"
          :size="17"
        />

        <PanelLeftClose
          v-else
          :size="17"
        />
      </button>
    </div>

    <nav class="sidebar-navigation">
      <section>
        <p
          v-if="!collapsed"
          class="sidebar-section-label"
        >
          WORKSPACE
        </p>

        <RouterLink
          :to="{ name: 'new-chat' }"
          class="new-chat-button"
          :class="{
            'router-link-active': route.name === 'new-chat',
          }"
          :title="collapsed ? 'New chat' : undefined"
        >
          <Plus :size="17" />

          <span
            v-if="!collapsed"
            class="nav-label"
          >
            New chat
          </span>
        </RouterLink>

        <div class="conversation-section">
          <div
            class="conversation-heading"
            :title="collapsed ? 'Recent conversations' : undefined"
          >
            <MessageSquare :size="16" />

            <span
              v-if="!collapsed"
              class="nav-label"
            >
              Recent conversations
            </span>
          </div>

          <template v-if="!collapsed">
            <div
              v-if="isLoadingConversations && conversations.length === 0"
              class="sidebar-empty"
            >
              Loading conversations...
            </div>

            <div
              v-else-if="conversationError && conversations.length === 0"
              class="sidebar-empty"
            >
              {{ conversationError }}
            </div>

            <div
              v-else-if="conversations.length === 0"
              class="sidebar-empty"
            >
              No conversations yet.
            </div>

            <div
              v-else
              class="conversation-list"
            >
              <RouterLink
                v-for="conversation in conversations"
                :key="conversation.id"
                :to="{
                  name: 'conversation',
                  params: {
                    conversationId: conversation.id,
                  },
                }"
                class="conversation-link"
                :class="{
                  'conversation-link-active': isActiveConversation(
                    conversation.id,
                  ),
                }"
                :title="conversation.title || 'New conversation'"
              >
                <span class="conversation-title">
                  {{ conversation.title || 'New conversation' }}
                </span>
              </RouterLink>
            </div>
          </template>
        </div>
      </section>

      <section class="mt-8">
        <p
          v-if="!collapsed"
          class="sidebar-section-label"
        >
          PREFERENCES
        </p>

        <RouterLink
          :to="{ name: 'settings' }"
          class="nav-link"
          :title="collapsed ? 'Settings' : undefined"
        >
          <Settings :size="17" />

          <span
            v-if="!collapsed"
            class="nav-label"
          >
            Settings
          </span>
        </RouterLink>
      </section>
    </nav>

    <div class="sidebar-footer">
      <div class="sidebar-user">
        <div
          class="user-avatar"
          :title="collapsed
            ? auth.user.value?.display_name ?? 'Root AI User'
            : undefined"
        >
          {{ auth.user.value?.display_name?.charAt(0).toUpperCase() ?? 'U' }}
        </div>

        <div
          v-if="!collapsed"
          class="sidebar-footer-text min-w-0 flex-1"
        >
          <p class="truncate text-xs font-semibold">
            {{ auth.user.value?.display_name ?? 'Root AI User' }}
          </p>

          <p class="truncate text-[10px] subtle">
            {{ auth.user.value?.email ?? 'Account' }}
          </p>
        </div>

        <button
          class="icon-button !h-8 !w-8"
          :class="{ 'sidebar-logout-collapsed': collapsed }"
          type="button"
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

<style scoped>
.sidebar {
  transition:
    width 180ms ease,
    min-width 180ms ease,
    flex-basis 180ms ease;
}

.sidebar.sidebar-collapsed {
  width: 76px !important;
  min-width: 76px !important;
  max-width: 76px !important;
  flex: 0 0 76px !important;
}

.sidebar-collapsed .sidebar-brand {
  justify-content: center;
  position: relative;
}

.sidebar-collapsed .brand-mark {
  flex-shrink: 0;
}

.sidebar-toggle {
  flex-shrink: 0;
}

.sidebar-collapsed .sidebar-toggle {
  position: absolute;
  right: -8px;
  top: 50%;
  transform: translateY(-50%);
  z-index: 2;
}

.sidebar-collapsed .sidebar-navigation {
  padding-left: 10px;
  padding-right: 10px;
}

.sidebar-collapsed .sidebar-section-label {
  display: none;
}

.sidebar-collapsed .new-chat-button,
.sidebar-collapsed .nav-link,
.sidebar-collapsed .conversation-heading {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.sidebar-collapsed .conversation-heading {
  display: flex;
}

.sidebar-collapsed .sidebar-footer {
  padding-left: 10px;
  padding-right: 10px;
}

.sidebar-collapsed .sidebar-user {
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px;
}

.sidebar-logout-collapsed {
  margin: 0 auto;
}

@media (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }
}
</style>