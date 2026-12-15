
<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUp, Square } from 'lucide-vue-next'

import type { Model, Provider } from '@/types/api'

const props = defineProps<{
  modelValue: string
  providers: Provider[]
  models: Model[]
  selectedProviderId: string
  selectedModelId: string
  isLoadingOptions: boolean
  isGenerating: boolean
  canSend: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  'update:selectedProviderId': [value: string]
  'update:selectedModelId': [value: string]
  send: []
  stop: []
}>()

const availableModels = computed(() =>
  props.models.filter(
    (model) => model.provider_id === props.selectedProviderId,
  ),
)

const currentModel = computed(() =>
  props.models.find(
    (model) => model.id === props.selectedModelId,
  ),
)

function handleKeydown(event: KeyboardEvent): void {
  if (
    event.key === 'Enter' &&
    !event.shiftKey &&
    !event.isComposing
  ) {
    event.preventDefault()

    if (props.canSend) {
      emit('send')
    }
  }
}
</script>

<template>
  <div class="chat-composer-area">
    <div class="model-toolbar">
      <label>
        <span class="sr-only">Provider</span>

        <select
          :value="selectedProviderId"
          :disabled="isLoadingOptions"
          @change="
            emit(
              'update:selectedProviderId',
              ($event.target as HTMLSelectElement).value,
            )
          "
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
          :value="selectedModelId"
          :disabled="isLoadingOptions || !availableModels.length"
          @change="
            emit(
              'update:selectedModelId',
              ($event.target as HTMLSelectElement).value,
            )
          "
        >
          <option
            v-for="model in availableModels"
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
      @submit.prevent="emit('send')"
    >
      <textarea
        :value="modelValue"
        rows="2"
        placeholder="Message Root AI..."
        :disabled="!selectedModelId"
        @input="
          emit(
            'update:modelValue',
            ($event.target as HTMLTextAreaElement).value,
          )
        "
        @keydown="handleKeydown"
      />

      <div class="composer-actions">
        <span class="muted text-xs">
          {{ currentModel?.display_name ?? 'Select a model to begin' }}
        </span>

        <button
          v-if="isGenerating"
          type="button"
          class="send-button"
          aria-label="Stop generation"
          @click="emit('stop')"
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

    <p class="composer-hint">
      Enter to send · Shift + Enter for a new line
    </p>
  </div>
</template>
