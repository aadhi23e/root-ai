
<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import {
  LogOut,
  MessageSquare,
  Plus,
  Settings,
  Sprout,
} from 'lucide-vue-next'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { api } from '@/services/api'
import type { Conversation } from '@/types/api'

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
          :to="{ name: 'new-chat' }"
          class="new-chat-button"
          :class="{ 'router-link-active': route.name === 'new-chat' }"
        >
          <Plus :size="17" />
          <span class="nav-label">New chat</span>
        </RouterLink>

        <div class="conversation-section">
          <div class="conversation-heading">
            <MessageSquare :size="16" />
            <span class="nav-label">Recent conversations</span>
          </div>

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
                params: { conversationId: conversation.id },
              }"
              class="conversation-link"
              :class="{
                'conversation-link-active': isActiveConversation(conversation.id),
              }"
              :title="conversation.title"
            >
              <span class="conversation-title">
                {{ conversation.title || 'New conversation' }}
              </span>
            </RouterLink>
          </div>
        </div>
      </section>

      <section class="mt-8">
        <p class="sidebar-section-label">
          PREFERENCES
        </p>

        <RouterLink
          :to="{ name: 'settings' }"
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
