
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
  MoreHorizontal,
  Trash2,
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

const openMenuId = ref<string | null>(null)
const deletingConversationId = ref<string | null>(null)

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
    conversationError.value =
      error instanceof Error
        ? error.message
        : 'Unable to load conversations.'
  } finally {
    isLoadingConversations.value = false
  }
}

async function deleteConversation(
  conversation: Conversation,
): Promise<void> {
  const confirmed = window.confirm(
    `Delete "${conversation.title || 'New conversation'}"? This action cannot be undone.`,
  )

  if (!confirmed) {
    openMenuId.value = null
    return
  }

  deletingConversationId.value = conversation.id
  openMenuId.value = null
  conversationError.value = ''

  try {
    await api.deleteConversation(conversation.id)

    conversations.value = conversations.value.filter(
      (item) => item.id !== conversation.id,
    )

    if (activeConversationId.value === conversation.id) {
      await router.replace({ name: 'new-chat' })
    }
  } catch (error) {
    conversationError.value =
      error instanceof Error
        ? error.message
        : 'Unable to delete conversation.'
  } finally {
    deletingConversationId.value = null
  }
}

async function logout(): Promise<void> {
  auth.logout()
  await router.replace({ name: 'login' })
}

function isActiveConversation(id: string): boolean {
  return activeConversationId.value === id
}

function toggleConversationMenu(id: string): void {
  openMenuId.value = openMenuId.value === id ? null : id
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

    openMenuId.value = null
    void loadConversations()
  },
)
</script>

<template>
  <aside
    class="sidebar"
    :class="{ 'sidebar-collapsed': collapsed }"
  >
    <!-- Brand -->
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

    <!-- Navigation -->
    <nav class="sidebar-navigation">
      <!-- Workspace -->
      <section class="sidebar-workspace">
        <p
          v-if="!collapsed"
          class="sidebar-section-label"
        >
          WORKSPACE
        </p>

        <!-- New Chat -->
        <RouterLink
          :to="{ name: 'new-chat' }"
          class="new-chat-button"
          :class="{
            'new-chat-active': route.name === 'new-chat',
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

        <!-- Conversations -->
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

            <!-- Independent scroll area -->
            <div
              v-else
              class="conversation-scroll"
            >
              <div class="conversation-list">
                <div
                  v-for="conversation in conversations"
                  :key="conversation.id"
                  class="conversation-item"
                  :class="{
                    'conversation-item-active': isActiveConversation(
                      conversation.id,
                    ),
                  }"
                >
                  <!-- Conversation link -->
                  <RouterLink
                    :to="{
                      name: 'conversation',
                      params: {
                        conversationId: conversation.id,
                      },
                    }"
                    class="conversation-link"
                    :title="conversation.title || 'New conversation'"
                  >
                    <span class="conversation-title">
                      {{ conversation.title || 'New conversation' }}
                    </span>
                  </RouterLink>

                  <!-- Conversation menu -->
                  <div class="conversation-menu-wrapper">
                    <button
                      type="button"
                      class="conversation-menu-trigger"
                      :class="{
                        'conversation-menu-visible':
                          openMenuId === conversation.id,
                      }"
                      :disabled="
                        deletingConversationId === conversation.id
                      "
                      title="Conversation options"
                      :aria-label="`Options for ${conversation.title || 'conversation'}`"
                      :aria-expanded="openMenuId === conversation.id"
                      @click.stop="toggleConversationMenu(conversation.id)"
                    >
                      <MoreHorizontal :size="17" />
                    </button>

                    <div
                      v-if="openMenuId === conversation.id"
                      class="conversation-menu"
                    >
                      <button
                        type="button"
                        class="conversation-menu-delete"
                        :disabled="
                          deletingConversationId === conversation.id
                        "
                        @click.stop="deleteConversation(conversation)"
                      >
                        <Trash2 :size="15" />

                        <span>
                          {{
                            deletingConversationId === conversation.id
                              ? 'Deleting...'
                              : 'Delete'
                          }}
                        </span>
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>
      </section>

      <!-- Preferences -->
      <section class="sidebar-preferences">
        <p
          v-if="!collapsed"
          class="sidebar-section-label"
        >
          PREFERENCES
        </p>

        <RouterLink
          :to="{ name: 'settings' }"
          class="nav-link"
          :class="{
            'nav-link-active': route.name === 'settings',
          }"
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

    <!-- User footer -->
    <div class="sidebar-footer">
      <div class="sidebar-user">
        <div
          class="user-avatar"
          :title="
            collapsed
              ? auth.user.value?.display_name ?? 'Root AI User'
              : undefined
          "
        >
          {{
            auth.user.value?.display_name?.charAt(0).toUpperCase() ?? 'U'
          }}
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
/* ========================================
   Sidebar layout
======================================== */

.sidebar {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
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

/* ========================================
   Brand alignment
======================================== */

.sidebar-brand {
  flex-shrink: 0;
}

.brand-mark {
  flex-shrink: 0;
}

.sidebar-toggle {
  flex-shrink: 0;
}

.sidebar-collapsed .sidebar-brand {
  position: relative;
  justify-content: center;
}

.sidebar-collapsed .sidebar-toggle {
  position: absolute;
  top: 50%;
  right: -8px;
  z-index: 5;
  transform: translateY(-50%);
}

/* ========================================
   Navigation layout
======================================== */

.sidebar-navigation {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  padding: 16px 12px 12px;
}

.sidebar-workspace {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
}

.sidebar-section-label {
  flex-shrink: 0;
  margin: 0 8px 9px;
}

.sidebar-preferences {
  flex-shrink: 0;
  padding-top: 12px;
  margin-top: 8px;
  border-top: 1px solid var(--border-color, rgba(128, 128, 128, 0.15));
}

.sidebar-preferences .sidebar-section-label {
  margin-bottom: 7px;
}

/* ========================================
   New Chat and Settings alignment
   Keep existing colors from global styles
======================================== */

.new-chat-button,
.nav-link {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 100%;
  min-height: 38px;
  flex-shrink: 0;
  padding: 0 11px;
  border: 1px solid transparent;
  border-radius: 8px;
  text-decoration: none;
}

.new-chat-button {
  margin-bottom: 20px;
}

.new-chat-button > svg,
.nav-link > svg {
  flex-shrink: 0;
}

.new-chat-button .nav-label,
.nav-link .nav-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ========================================
   Conversation section
======================================== */

.conversation-section {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
}

.conversation-heading {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 34px;
  flex-shrink: 0;
  padding: 0 9px;
  margin-bottom: 5px;
}

.conversation-heading > svg {
  flex-shrink: 0;
}

/* ========================================
   Conversation scrolling
======================================== */

.conversation-scroll {
  flex: 1;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 2px 3px 8px 0;
  overscroll-behavior: contain;
}

.conversation-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

/* ========================================
   Conversation item alignment
======================================== */

.conversation-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 2px;
  width: 100%;
  min-width: 0;
  min-height: 36px;
  padding: 3px 3px 3px 9px;
  border: 1px solid transparent;
  border-radius: 7px;
}

.conversation-item .conversation-link {
  display: flex;
  flex: 1;
  align-items: center;
  min-width: 0;
  min-height: 28px;
}

.conversation-title {
  display: block;
  width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Active conversation uses existing theme colors */

.conversation-item-active {
  background: var(--surface-hover, rgba(128, 128, 128, 0.1));
  border-color: var(--border-color, transparent);
}

.conversation-item-active .conversation-link {
  font-weight: 600;
}

/* ========================================
   Three-dot menu
======================================== */

.conversation-menu-wrapper {
  position: relative;
  display: flex;
  flex-shrink: 0;
  align-items: center;
}

.conversation-menu-trigger {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 6px;
  color: var(--text-muted, #9ca3af);
  background: transparent;
  cursor: pointer;
  opacity: 1;
  visibility: visible;
  transition:
    background 150ms ease,
    color 150ms ease;
}

.conversation-menu-trigger:hover,
.conversation-menu-trigger:focus-visible,
.conversation-menu-trigger.conversation-menu-visible {
  color: var(--text-primary, #e5e7eb);
  background: var(--surface-hover, rgba(128, 128, 128, 0.15));
}

.conversation-menu-trigger:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

/* ========================================
   Dropdown
======================================== */

.conversation-menu {
  position: absolute;
  top: calc(100% + 4px);
  right: 0;
  z-index: 50;
  min-width: 145px;
  padding: 5px;
  border: 1px solid var(--border-color, #333);
  border-radius: 9px;
  background: var(--surface-primary, #191a20);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
}

.conversation-menu-delete {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  padding: 9px 10px;
  border: none;
  border-radius: 6px;
  color: #ef6464;
  background: transparent;
  text-align: left;
  font-size: 12px;
  cursor: pointer;
}

.conversation-menu-delete:hover {
  background: rgba(239, 100, 100, 0.1);
}

.conversation-menu-delete:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ========================================
   Empty state
======================================== */

.sidebar-empty {
  padding: 10px 9px;
}

/* ========================================
   Footer alignment
======================================== */

.sidebar-footer {
  flex-shrink: 0;
}

.sidebar-user {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}

.user-avatar {
  display: grid;
  flex-shrink: 0;
  place-items: center;
}

.sidebar-footer-text {
  flex: 1;
  min-width: 0;
}

/* ========================================
   Collapsed sidebar
======================================== */

.sidebar-collapsed .sidebar-navigation {
  padding-right: 10px;
  padding-left: 10px;
}

.sidebar-collapsed .sidebar-section-label {
  display: none;
}

.sidebar-collapsed .new-chat-button,
.sidebar-collapsed .nav-link,
.sidebar-collapsed .conversation-heading {
  justify-content: center;
  padding-right: 0;
  padding-left: 0;
}

.sidebar-collapsed .new-chat-button {
  width: 42px;
  margin-right: auto;
  margin-left: auto;
}

.sidebar-collapsed .conversation-heading {
  display: flex;
}

.sidebar-collapsed .sidebar-preferences {
  padding-top: 10px;
}

.sidebar-collapsed .sidebar-footer {
  padding-right: 10px;
  padding-left: 10px;
}

.sidebar-collapsed .sidebar-user {
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px;
}

.sidebar-logout-collapsed {
  margin: 0 auto;
}

/* ========================================
   Reduced motion
======================================== */

@media (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }

  .conversation-menu-trigger {
    transition: none;
  }
}
</style>
