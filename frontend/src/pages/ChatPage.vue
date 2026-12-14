<script setup lang="ts">
import {
  ArrowUp,
  MessageSquare,
  Paperclip,
  Sprout,
  WandSparkles,
} from 'lucide-vue-next'
</script>

<template>
  <section class="chat-page">
    <div class="chat-welcome">
      <div class="brand-mark mx-auto !h-16 !w-16 !rounded-2xl">
        <Sprout :size="34" />
      </div>

      <p class="mt-7 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--accent)]">
        Intelligence, grounded at the root.
      </p>

      <h1 class="mt-3 text-3xl font-semibold tracking-tight">
        What are we working on?
      </h1>

      <p class="mx-auto mt-3 max-w-lg text-sm leading-6 muted">
        Start a conversation with your AI models. Your workspace is ready
        for ideas, questions and problem solving.
      </p>

      <div class="mt-8 grid w-full max-w-xl gap-3 sm:grid-cols-2">
        <article class="suggestion-card">
          <MessageSquare :size="18" />
          <div>
            <h3 class="text-sm font-medium">
              Explore an idea
            </h3>
            <p class="mt-1 text-xs muted">
              Think through a new concept.
            </p>
          </div>
        </article>

        <article class="suggestion-card">
          <WandSparkles :size="18" />
          <div>
            <h3 class="text-sm font-medium">
              Build something
            </h3>
            <p class="mt-1 text-xs muted">
              Work through a coding problem.
            </p>
          </div>
        </article>
      </div>
    </div>

    <div class="chat-composer-placeholder">
      <textarea
        disabled
        rows="2"
        placeholder="Chat interface is being connected..."
        aria-label="Chat message"
      />

      <div class="flex items-center justify-between">
        <button
          class="icon-button"
          disabled
          aria-label="Attach file"
          title="File attachments are coming later"
        >
          <Paperclip :size="17" />
        </button>

        <button
          class="send-button"
          disabled
          aria-label="Send message"
        >
          <ArrowUp :size="18" />
        </button>
      </div>
    </div>

    <p class="mt-3 text-center text-[10px] subtle">
      Select a model and start chatting when the chat integration is ready.
    </p>
  </section>
</template>