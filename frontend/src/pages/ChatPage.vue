
<script setup lang="ts">
import {
  computed,
  onMounted,
  onUnmounted,
  ref,
  watch,
} from 'vue'

import { useRoute, useRouter } from 'vue-router'

import {
  MessageSquare,
  Sparkles,
} from 'lucide-vue-next'

import ChatComposer from '@/components/chat/ChatComposer.vue'
import ChatMessageList from '@/components/chat/ChatMessageList.vue'

import { api } from '@/services/api'
import { useChatWorkspace } from '@/composables/useChatWorkspace'

import type { Model, Provider } from '@/types/api'

const route = useRoute()
const router = useRouter()

const {
  newChatState,
  getStateForConversation,
  loadConversation,
  loadInitialConversations,
  sendMessage,
  stopGeneration,
  retryGeneration,
  disposeWorkspace,
} = useChatWorkspace()

const providers = ref<Provider[]>([])
const models = ref<Model[]>([])

const selectedProviderId = ref('')
const selectedModelId = ref('')

const isLoadingOptions = ref(false)
const optionsError = ref('')

const conversationId = computed<string | null>(() => {
  const value = route.params.conversationId

  return typeof value === 'string' ? value : null
})

const activeState = computed(() => {
  if (!conversationId.value) {
    return newChatState
  }

  return getStateForConversation(conversationId.value)
})

const currentModel = computed(() =>
  models.value.find(
    (model) => model.id === selectedModelId.value,
  ),
)

const isGenerating = computed(
  () =>
    activeState.value.generationStatus === 'queued' ||
    activeState.value.generationStatus === 'running',
)

const canSend = computed(
  () =>
    activeState.value.draft.trim().length > 0 &&
    Boolean(selectedModelId.value) &&
    !isGenerating.value &&
    !activeState.value.isStopping,
)

async function loadOptions(): Promise<void> {
  isLoadingOptions.value = true
  optionsError.value = ''

  try {
    const [providerResult, modelResult] = await Promise.all([
      api.getProviders(),
      api.getModels(),
    ])

    providers.value = providerResult.items.filter(
      (provider) => provider.is_enabled,
    )

    models.value = modelResult.items.filter(
      (model) => model.is_enabled && model.supports_streaming,
    )

    if (!selectedProviderId.value) {
      selectedProviderId.value = providers.value[0]?.id ?? ''
    }

    const providerHasSelectedModel = models.value.some(
      (model) =>
        model.id === selectedModelId.value &&
        model.provider_id === selectedProviderId.value,
    )

    if (!providerHasSelectedModel) {
      const firstModel =
        models.value.find(
          (model) => model.provider_id === selectedProviderId.value,
        ) ?? models.value[0]

      selectedModelId.value = firstModel?.id ?? ''

      if (firstModel) {
        selectedProviderId.value = firstModel.provider_id
      }
    }
  } catch (error) {
    optionsError.value =
      error instanceof Error
        ? error.message
        : 'Could not load providers and models.'
  } finally {
    isLoadingOptions.value = false
  }
}

function handleProviderChange(providerId: string): void {
  selectedProviderId.value = providerId

  const firstModel = models.value.find(
    (model) => model.provider_id === providerId,
  )

  selectedModelId.value = firstModel?.id ?? ''
}

async function handleSend(): Promise<void> {
  const model = currentModel.value

  if (!model || !canSend.value) return

  await sendMessage(
    conversationId.value,
    model,
    (createdConversationId) => {
      void router.replace({
        name: 'conversation',
        params: {
          conversationId: createdConversationId,
        },
      })
    },
  )
}

function handleStop(): void {
  if (!conversationId.value) return

  void stopGeneration(conversationId.value)
}

async function handleRetry(): Promise<void> {
  if (!conversationId.value) return

  await retryGeneration(conversationId.value)
}

function useSuggestion(value: string): void {
  activeState.value.draft = value
}

watch(
  conversationId,
  async (id) => {
    if (id) {
      await loadConversation(id)
    }
  },
  { immediate: true },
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
    loadInitialConversations(),
  ])
})

onUnmounted(() => {
  disposeWorkspace()
})
</script>

<template>
  <section class="chat-workspace">
    <div
      v-if="optionsError"
      class="form-error mb-3"
      role="alert"
    >
      {{ optionsError }}
    </div>

    <div
      v-if="activeState.errorMessage"
      class="form-error mb-3"
      role="alert"
    >
      {{ activeState.errorMessage }}
    </div>

    <ChatMessageList
      :messages="activeState.messages"
      :assistant-draft="activeState.assistantDraft"
      :generation-status="activeState.generationStatus"
      :generation-error="activeState.generationError"
      :is-loading="activeState.isLoadingHistory"
      :is-stopping="activeState.isStopping"
      @retry="handleRetry"
    />

    <div
      v-if="
        !conversationId &&
          activeState.messages.length === 0 &&
          !activeState.draft
      "
      class="chat-suggestions"
    >
      <button
        type="button"
        @click="
          useSuggestion(
            'Help me understand a new technical concept.',
          )
        "
      >
        <MessageSquare :size="18" />

        <span>
          <strong>Explore an idea</strong>
          <small>Think through a new concept.</small>
        </span>
      </button>

      <button
        type="button"
        @click="
          useSuggestion(
            'Help me plan and build a software project.',
          )
        "
      >
        <Sparkles :size="18" />

        <span>
          <strong>Build something</strong>
          <small>Work through a coding problem.</small>
        </span>
      </button>
    </div>

    <ChatComposer
      v-model="activeState.draft"
      :providers="providers"
      :models="models"
      :selected-provider-id="selectedProviderId"
      :selected-model-id="selectedModelId"
      :is-loading-options="isLoadingOptions"
      :is-generating="isGenerating"
      :can-send="canSend"
      @update:selected-provider-id="handleProviderChange"
      @update:selected-model-id="selectedModelId = $event"
      @send="handleSend"
      @stop="handleStop"
    />
  </section>
</template>
