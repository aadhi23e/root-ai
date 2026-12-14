
<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowUp,
  LoaderCircle,
  MessageSquare,
  Square,
  Sparkles,
} from 'lucide-vue-next'
import { api, ApiError } from '@/services/api'
import type { Conversation, Message, Model, Provider } from '@/types/api'

const route = useRoute()
const router = useRouter()

const conversations = ref<Conversation[]>([])
const messages = ref<Message[]>([])
const providers = ref<Provider[]>([])
const models = ref<Model[]>([])

const selectedProviderId = ref('')
const selectedModelId = ref('')
const prompt = ref('')
const isLoadingHistory = ref(false)
const isSending = ref(false)
const isLoadingOptions = ref(false)
const errorMessage = ref('')
const assistantDraft = ref('')
const generationId = ref<string | null>(null)

const activeConversationId = ref<string | null>(null)
const generationStopped = ref(false)

const controller = ref<AbortController | null>(null)
const messageContainer = ref<HTMLElement | null>(null)

const conversationId = computed(
  () => route.params.conversationId as string | undefined,
)
const currentModel = computed(
  () => models.value.find((model) => model.id === selectedModelId.value),
)
const canSend = computed(
  () =>
    prompt.value.trim().length > 0 &&
    Boolean(selectedModelId.value) &&
    !isSending.value,
)

function scrollToBottom(): void {
  nextTick(() => {
    messageContainer.value?.scrollTo({
      top: messageContainer.value.scrollHeight,
      behavior: 'smooth',
    })
  })
}

async function loadConversations(): Promise<void> {
  const result = await api.getConversations()
  conversations.value = result.items
}

async function loadOptions(): Promise<void> {
  isLoadingOptions.value = true
  errorMessage.value = ''

  try {
    const [providerResult, modelResult] = await Promise.all([
      api.getProviders(),
      api.getModels(),
    ])

    providers.value = providerResult.items.filter((item) => item.is_enabled)
    models.value = modelResult.items.filter((item) => item.is_enabled)

    if (!selectedProviderId.value) {
      selectedProviderId.value = providers.value[0]?.id ?? ''
    }

    const firstModel = models.value.find(
      (item) => item.provider_id === selectedProviderId.value,
    ) ?? models.value[0]

    if (!selectedModelId.value || !models.value.some(
      (item) => item.id === selectedModelId.value,
    )) {
      selectedModelId.value = firstModel?.id ?? ''
    }

    if (firstModel && !selectedProviderId.value) {
      selectedProviderId.value = firstModel.provider_id
    }
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Could not load providers and models.'
  } finally {
    isLoadingOptions.value = false
  }
}

async function loadConversation(id: string): Promise<void> {
  isLoadingHistory.value = true
  errorMessage.value = ''
  messages.value = []
  assistantDraft.value = ''

  try {
    const [conversation, messageResult] = await Promise.all([
      api.getConversation(id),
      api.getMessages(id),
    ])

    if (conversation.status === 'archived') {
      errorMessage.value = 'This conversation is archived.'
    }

    messages.value = messageResult.items
    scrollToBottom()
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Could not load this conversation.'
  } finally {
    isLoadingHistory.value = false
  }
}

async function refreshConversationList(): Promise<void> {
  try {
    await loadConversations()
  } catch {
    // Keep the workspace usable if the sidebar refresh fails.
  }
}


function handleStreamEvent(
  event: string,
  payload: Record<string, unknown>,
): void {
  if (event === 'generation.started') {
    generationId.value = String(payload.generation_id ?? '')
  }

  if (event === 'generation.delta') {
    assistantDraft.value += String(payload.content ?? '')
    scrollToBottom()
  }

  if (event === 'generation.completed') {
    const message = payload.message as Message | undefined

    if (message) {
      messages.value.push(message)
    } else if (assistantDraft.value) {
      messages.value.push({
        id: crypto.randomUUID(),
        conversation_id: activeConversationId.value ?? '',
        role: 'assistant',
        content: assistantDraft.value,
        status: 'completed',
        parent_message_id: null,
        edited_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      })
    }

    assistantDraft.value = ''
    generationId.value = null
    generationStopped.value = false
    scrollToBottom()
  }

  if (event === 'generation.failed') {
    errorMessage.value = String(
      payload.message ?? 'The generation failed.',
    )
    generationId.value = null
  }

  if (event === 'generation.cancelled') {
    generationId.value = null
    generationStopped.value = true
  }
}



async function sendMessage(): Promise<void> {
  const content = prompt.value.trim()

  if (!content || !selectedModelId.value || isSending.value) return

  errorMessage.value = ''
  prompt.value = ''
  isSending.value = true
  assistantDraft.value = ''
  generationStopped.value = false

  const optimisticMessage: Message = {
    id: crypto.randomUUID(),
    conversation_id: conversationId.value ?? '',
    role: 'user',
    content,
    status: 'completed',
    parent_message_id: null,
    edited_at: null,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  }

  messages.value.push(optimisticMessage)
  scrollToBottom()

  try {
    let id = conversationId.value

    if (!id) {
      const conversation = await api.createConversation(
        content.slice(0, 60),
      )

      id = conversation.id
    }

    activeConversationId.value = id
    optimisticMessage.conversation_id = id

    if (conversationId.value !== id) {
      await router.replace({
        name: 'conversation',
        params: { conversationId: id },
      })
    }

    await refreshConversationList()

    const abortController = new AbortController()
    controller.value = abortController

    await api.streamGeneration(
      id,
      {
        message: content,
        model_id: selectedModelId.value,
        temperature: 0.7,
        max_output_tokens: currentModel.value?.max_output_tokens ?? 1024,
      },
      abortController.signal,
      handleStreamEvent,
    )

    if (!abortController.signal.aborted && !errorMessage.value) {
      await loadConversation(id)
      await refreshConversationList()
    }
  } catch (error) {
    if (!(error instanceof DOMException && error.name === 'AbortError')) {
      errorMessage.value = error instanceof ApiError
        ? error.message
        : 'Unable to generate a response.'
    }
  } finally {
    isSending.value = false
    controller.value = null
    generationId.value = null

    // Do not clear assistantDraft here.
    // A stopped or failed generation may have useful partial output.
  }
}



async function stopGeneration(): Promise<void> {
  const id = generationId.value

  generationStopped.value = true

  // Immediately stop the client-side stream.
  controller.value?.abort()

  // Ask the backend to cancel the generation as well.
  if (id) {
    try {
      await api.cancelGeneration(id)
    } catch {
      // The client stream is already aborted.
    }
  }
}


// function startNewChat(): void {
//   if (isSending.value) return
//   prompt.value = ''
//   messages.value = []
//   errorMessage.value = ''
//   void router.push({ name: 'new-chat' })
// }

watch(
  () => route.params.conversationId,
  async (id) => {
    if (typeof id === 'string') {
      if (
        isSending.value &&
        id === activeConversationId.value
      ) {
        return
      }

      activeConversationId.value = id
      await loadConversation(id)
    } else {
      if (isSending.value) {
        controller.value?.abort()
      }

      activeConversationId.value = null
      messages.value = []
      assistantDraft.value = ''
      generationStopped.value = false
      errorMessage.value = ''
    }
  },
)


watch(selectedProviderId, (providerId) => {
  const available = models.value.filter(
    (model) => model.provider_id === providerId,
  )

  if (!available.some((model) => model.id === selectedModelId.value)) {
    selectedModelId.value = available[0]?.id ?? ''
  }
})

onMounted(async () => {
  await Promise.all([
    loadOptions(),
    refreshConversationList(),
  ])

  if (conversationId.value) {
    await loadConversation(conversationId.value)
  }
})

onUnmounted(() => {
  controller.value?.abort()
})
</script>


<template>
  <section class="chat-workspace">
    <!-- Scrollable message area -->
    <div
      ref="messageContainer"
      class="chat-messages"
    >
      <div
        v-if="isLoadingHistory"
        class="chat-empty"
      >
        <LoaderCircle
          class="animate-spin"
          :size="24"
        />
        <p>Loading conversation...</p>
      </div>

      <div
        v-else-if="
          messages.length === 0 &&
            !assistantDraft &&
            !isSending &&
            !generationStopped
        "
        class="chat-empty"
      >
        <div class="brand-mark mx-auto">
          <Sparkles :size="25" />
        </div>

        <p class="chat-eyebrow">
          INTELLIGENCE, GROUNDED AT THE ROOT.
        </p>

        <h1>What are we working on?</h1>

        <p class="muted">
          Start a conversation with your AI models.
          Your workspace is ready for ideas, questions and problem solving.
        </p>

        <div class="chat-suggestions">
          <button
            @click="prompt = 'Help me understand a new technical concept.'"
          >
            <MessageSquare :size="18" />
            <span>
              <strong>Explore an idea</strong>
              <small>Think through a new concept.</small>
            </span>
          </button>

          <button
            @click="prompt = 'Help me plan and build a software project.'"
          >
            <Sparkles :size="18" />
            <span>
              <strong>Build something</strong>
              <small>Work through a coding problem.</small>
            </span>
          </button>
        </div>
      </div>

      <div
        v-else
        class="message-list"
      >
        <!-- Existing conversation messages -->
        <article
          v-for="message in messages"
          :key="message.id"
          class="message-row"
          :class="
            message.role === 'user'
              ? 'message-user'
              : 'message-assistant'
          "
        >
          <div class="message-bubble">
            <div class="message-role">
              {{ message.role === 'user' ? 'You' : 'Root AI' }}
            </div>

            <p class="whitespace-pre-wrap">
              {{ message.content }}
            </p>
          </div>
        </article>

        <!-- Current assistant generation -->
        <article
          v-if="isSending || assistantDraft || generationStopped"
          class="message-row message-assistant"
        >
          <div class="message-bubble">
            <div class="message-role">
              Root AI
            </div>

            <!-- Waiting for the first token -->
            <div
              v-if="isSending && !assistantDraft"
              class="thinking-indicator"
              role="status"
              aria-live="polite"
            >
              <LoaderCircle
                :size="17"
                class="animate-spin"
              />
              <span>Root AI is thinking...</span>
            </div>

            <!-- Stopped before receiving a response -->
            <div
              v-else-if="generationStopped && !assistantDraft"
              class="generation-status"
              role="status"
            >
              Generation stopped before a response was received.
            </div>

            <!-- Streaming or partially received response -->
            <template v-else>
              <p class="whitespace-pre-wrap">
                {{ assistantDraft }}<span
                  v-if="isSending"
                  class="stream-cursor"
                >▋</span>
              </p>

              <div
                v-if="generationStopped"
                class="generation-status"
                role="status"
              >
                Generation stopped
              </div>
            </template>
          </div>
        </article>
      </div>
    </div>

    <!-- Fixed composer area: outside the scrollable message area -->
    <div class="chat-composer-area">
      <div
        v-if="errorMessage"
        class="form-error mb-3"
        role="alert"
      >
        {{ errorMessage }}
      </div>

      <div class="model-toolbar">
        <label>
          <span class="sr-only">Provider</span>

          <select
            v-model="selectedProviderId"
            :disabled="isLoadingOptions || isSending"
          >
            <option
              v-for="provider in providers"
              :key="provider.id"
              :value="provider.id"
            >
              {{ provider.name }}
            </option>
          </select>
        </label>

        <label>
          <span class="sr-only">Model</span>

          <select
            v-model="selectedModelId"
            :disabled="isLoadingOptions || isSending || !models.length"
          >
            <option
              v-for="model in models.filter(
                (item) => item.provider_id === selectedProviderId,
              )"
              :key="model.id"
              :value="model.id"
            >
              {{ model.display_name }}
            </option>
          </select>
        </label>
      </div>

      <form
        class="chat-composer"
        @submit.prevent="sendMessage"
      >
        <textarea
          v-model="prompt"
          rows="2"
          placeholder="Message Root AI..."
          :disabled="isSending || !selectedModelId"
          @keydown.enter.exact.prevent="sendMessage"
        />

        <div class="composer-actions">
          <span class="muted text-xs">
            {{ currentModel?.display_name ?? 'Select a model to begin' }}
          </span>

          <button
            v-if="isSending"
            type="button"
            class="send-button"
            aria-label="Stop generation"
            @click="stopGeneration"
          >
            <Square :size="17" />
          </button>

          <button
            v-else
            type="submit"
            class="send-button"
            aria-label="Send message"
            :disabled="!canSend"
          >
            <ArrowUp :size="19" />
          </button>
        </div>
      </form>
    </div>
  </section>
</template>
