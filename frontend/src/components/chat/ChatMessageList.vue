
<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { LoaderCircle, Sparkles } from 'lucide-vue-next'
import type { Message } from '@/types/api'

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
}>()

const container = ref<HTMLElement | null>(null)

const isGenerating = () =>
  props.generationStatus === 'queued' ||
  props.generationStatus === 'running'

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
        </div>
      </article>

      <article
        v-if="
          isGenerating() ||
            assistantDraft ||
            generationStatus === 'cancelled' ||
            generationStatus === 'failed'
        "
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
            <span>Root AI is thinking...</span>
          </div>

          <template v-else>
            <p class="whitespace-pre-wrap">
              {{ assistantDraft }}
              <span
                v-if="isGenerating()"
                class="stream-cursor"
              >▋</span>
            </p>
          </template>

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
            {{ generationError || 'Generation failed.' }}
          </div>
        </div>
      </article>
    </div>
  </div>
</template>
