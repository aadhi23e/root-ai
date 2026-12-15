
<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import {
  Check,
  Copy,
  LoaderCircle,
  RefreshCw,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-vue-next'

import type { Message } from '@/types/api'

type Feedback = 'like' | 'dislike'

const props = defineProps<{
  messages: Message[]
  assistantDraft: string
  generationStatus:
    | 'idle'
    | 'queued'
    | 'running'
    | 'completed'
    | 'failed'
    | 'cancelled'
  generationError: string
  isLoading: boolean
  isStopping?: boolean
}>()

const emit = defineEmits<{
  retry: []
}>()

const container = ref<HTMLElement | null>(null)

const copiedMessageId = ref<string | null>(null)
const feedbackByMessage = ref<Record<string, Feedback>>({})

let copyResetTimer: ReturnType<typeof setTimeout> | null = null

const isGenerating = () =>
  props.generationStatus === 'queued' ||
  props.generationStatus === 'running'

const showAssistantDraft = () =>
  isGenerating() || Boolean(props.assistantDraft)

function scrollToBottom(): void {
  nextTick(() => {
    const element = container.value

    if (!element) return

    element.scrollTo({
      top: element.scrollHeight,
      behavior: 'smooth',
    })
  })
}

watch(
  () => [
    props.messages.length,
    props.assistantDraft,
    props.generationStatus,
  ],
  scrollToBottom,
)

async function copyText(
  text: string,
  messageId: string,
): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)

    copiedMessageId.value = messageId

    if (copyResetTimer) {
      clearTimeout(copyResetTimer)
    }

    copyResetTimer = setTimeout(() => {
      copiedMessageId.value = null
      copyResetTimer = null
    }, 1500)
  } catch {
    // Clipboard access may be unavailable in some browser contexts.
  }
}

function toggleFeedback(
  messageId: string,
  feedback: Feedback,
): void {
  const current = feedbackByMessage.value[messageId]

  const updated = { ...feedbackByMessage.value }

  if (current === feedback) {
    delete updated[messageId]
  } else {
    updated[messageId] = feedback
  }

  feedbackByMessage.value = updated
}
</script>

<template>
  <div
    ref="container"
    class="chat-messages"
  >
    <div
      v-if="isLoading"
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
          generationStatus === 'idle'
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
    </div>

    <div
      v-else
      class="message-list"
    >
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

          <div
            v-if="
              message.role === 'assistant' &&
                message.content.trim()
            "
            class="message-actions"
            aria-label="Response actions"
          >
            <button
              type="button"
              class="message-action"
              :title="
                copiedMessageId === message.id
                  ? 'Copied'
                  : 'Copy response'
              "
              :aria-label="
                copiedMessageId === message.id
                  ? 'Copied response'
                  : 'Copy response'
              "
              @click="copyText(message.content, message.id)"
            >
              <Check
                v-if="copiedMessageId === message.id"
                :size="16"
              />
              <Copy
                v-else
                :size="16"
              />
            </button>

            <button
              type="button"
              class="message-action"
              :class="{
                'message-action-active':
                  feedbackByMessage[message.id] === 'like',
              }"
              title="Like response"
              aria-label="Like response"
              :aria-pressed="
                feedbackByMessage[message.id] === 'like'
              "
              @click="toggleFeedback(message.id, 'like')"
            >
              <ThumbsUp :size="16" />
            </button>

            <button
              type="button"
              class="message-action"
              :class="{
                'message-action-active':
                  feedbackByMessage[message.id] === 'dislike',
              }"
              title="Dislike response"
              aria-label="Dislike response"
              :aria-pressed="
                feedbackByMessage[message.id] === 'dislike'
              "
              @click="toggleFeedback(message.id, 'dislike')"
            >
              <ThumbsDown :size="16" />
            </button>
          </div>
        </div>
      </article>

      <article
        v-if="showAssistantDraft()"
        class="message-row message-assistant"
      >
        <div class="message-bubble">
          <div class="message-role">
            Root AI
          </div>

          <div
            v-if="isGenerating() && !assistantDraft"
            class="thinking-indicator"
            role="status"
            aria-live="polite"
          >
            <LoaderCircle
              :size="17"
              class="animate-spin"
            />
            <span>
              {{ isStopping ? 'Stopping generation...' : 'Root AI is thinking...' }}
            </span>
          </div>

          <p
            v-else
            class="whitespace-pre-wrap"
          >
            {{ assistantDraft }}
            <span
              v-if="isGenerating()"
              class="stream-cursor"
            >▋</span>
          </p>

          <div
            v-if="assistantDraft && !isGenerating()"
            class="message-actions"
          >
            <button
              type="button"
              class="message-action"
              :title="
                copiedMessageId === 'assistant-draft'
                  ? 'Copied'
                  : 'Copy response'
              "
              aria-label="Copy response"
              @click="copyText(assistantDraft, 'assistant-draft')"
            >
              <Check
                v-if="copiedMessageId === 'assistant-draft'"
                :size="16"
              />
              <Copy
                v-else
                :size="16"
              />
            </button>
          </div>
        </div>
      </article>

      <div
        v-if="generationStatus === 'cancelled'"
        class="generation-status"
        role="status"
      >
        Generation stopped. The partial response is preserved.
      </div>

      <div
        v-if="generationStatus === 'failed'"
        class="generation-status"
        role="alert"
      >
        <span>
          {{ generationError || 'Generation failed.' }}
        </span>

        <button
          type="button"
          class="generation-retry"
          @click="emit('retry')"
        >
          <RefreshCw :size="14" />
          <span>Retry</span>
        </button>
      </div>
    </div>
  </div>
</template>
