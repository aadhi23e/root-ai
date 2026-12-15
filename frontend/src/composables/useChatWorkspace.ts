
import { computed, reactive } from 'vue'
import { ApiError, api } from '@/services/api'
import type {
  Conversation,
  GenerationEvent,
  GenerationStatus,
  Message,
  Model,
} from '@/types/api'

const NEW_CHAT_KEY = '__new_chat__'

export interface ConversationWorkspaceState {
  conversationId: string | null
  messages: Message[]
  draft: string
  assistantDraft: string
  generationId: string | null
  generationStatus: GenerationStatus | 'idle'
  isLoadingHistory: boolean
  isSending: boolean
  isLoaded: boolean
  errorMessage: string
  generationError: string
  controller: AbortController | null
  loadPromise: Promise<void> | null
  generationRequestId: string | null
  recoveryTimer: ReturnType<typeof setInterval> | null
}

const states = reactive(
  new Map<string, ConversationWorkspaceState>(),
)

const conversations = reactive<Conversation[]>([])

function createState(
  conversationId: string | null,
): ConversationWorkspaceState {
  return reactive({
    conversationId,
    messages: [],
    draft: '',
    assistantDraft: '',
    generationId: null,
    generationStatus: 'idle',
    isLoadingHistory: false,
    isSending: false,
    isLoaded: false,
    errorMessage: '',
    generationError: '',
    controller: null,
    loadPromise: null,
    generationRequestId: null,
    recoveryTimer: null,
  })
}

function getState(key: string): ConversationWorkspaceState {
  let state = states.get(key)

  if (!state) {
    state = createState(key === NEW_CHAT_KEY ? null : key)
    states.set(key, state)
  }

  return state
}

function getStateForConversation(
  conversationId: string | null,
): ConversationWorkspaceState {
  return getState(conversationId ?? NEW_CHAT_KEY)
}

function isActiveStatus(status: GenerationStatus): boolean {
  return status === 'queued' || status === 'running'
}

function isTerminalStatus(status: GenerationStatus): boolean {
  return (
    status === 'completed' ||
    status === 'failed' ||
    status === 'cancelled'
  )
}

function upsertMessage(
  state: ConversationWorkspaceState,
  message: Message,
): void {
  const index = state.messages.findIndex(
    (item) => item.id === message.id,
  )

  if (index >= 0) {
    state.messages[index] = message
  } else {
    state.messages.push(message)
  }

  state.messages.sort((a, b) => {
    const timeDifference =
      new Date(a.created_at).getTime() -
      new Date(b.created_at).getTime()

    if (timeDifference !== 0) return timeDifference

    return a.id.localeCompare(b.id)
  })
}

function createOptimisticMessage(
  conversationId: string,
  role: 'user' | 'assistant',
  content: string,
): Message {
  const now = new Date().toISOString()

  return {
    id: crypto.randomUUID(),
    conversation_id: conversationId,
    role,
    content,
    status: 'pending',
    parent_message_id: null,
    edited_at: null,
    created_at: now,
    updated_at: now,
  }
}

function updateConversationList(
  conversation: Conversation,
): void {
  const index = conversations.findIndex(
    (item) => item.id === conversation.id,
  )

  if (index >= 0) {
    conversations[index] = conversation
  } else {
    conversations.unshift(conversation)
  }

  conversations.sort(
    (a, b) =>
      new Date(b.updated_at).getTime() -
      new Date(a.updated_at).getTime(),
  )
}

async function refreshConversations(): Promise<void> {
  const result = await api.getConversations()

  conversations.splice(
    0,
    conversations.length,
    ...result.items,
  )
}

function stopRecoveryPolling(
  state: ConversationWorkspaceState,
): void {
  if (state.recoveryTimer) {
    clearInterval(state.recoveryTimer)
    state.recoveryTimer = null
  }
}

function applyRecoveredEvent(
  state: ConversationWorkspaceState,
  event: GenerationEvent,
): void {
  const payload = event.payload ?? {}

  if (
    event.event_type === 'generation.delta' ||
    event.event_type === 'generation_delta'
  ) {
    state.assistantDraft += String(payload.content ?? '')
  }

  if (event.event_type === 'generation.started') {
    const id = payload.generation_id

    if (typeof id === 'string') {
      state.generationId = id
    }
  }
}

async function refreshRecoveredGeneration(
  state: ConversationWorkspaceState,
): Promise<void> {
  const generationId = state.generationId

  if (!generationId || !state.conversationId) return

  try {
    const generation = await api.getGeneration(generationId)

    if (generation.conversation_id !== state.conversationId) {
      stopRecoveryPolling(state)
      return
    }

    state.generationStatus = generation.status

    if (isTerminalStatus(generation.status)) {
      stopRecoveryPolling(state)

      const messageResult = await api.getMessages(
        state.conversationId,
      )

      state.messages.splice(
        0,
        state.messages.length,
        ...messageResult.items,
      )

      if (generation.status === 'failed') {
        state.generationError =
          generation.error_message ?? 'The generation failed.'
      }

      return
    }
  } catch {
    // Recovery is best-effort. Keep the conversation usable.
  }
}

function startRecoveryPolling(
  state: ConversationWorkspaceState,
): void {
  stopRecoveryPolling(state)

  state.recoveryTimer = setInterval(() => {
    void refreshRecoveredGeneration(state)
  }, 1500)
}

async function recoverConversationGeneration(
  state: ConversationWorkspaceState,
): Promise<void> {
  if (!state.conversationId) return

  try {
    const result = await api.getConversationGenerations(
      state.conversationId,
    )

    const activeGeneration = result.items
      .filter((item) => isActiveStatus(item.status))
      .sort(
        (a, b) =>
          new Date(b.created_at).getTime() -
          new Date(a.created_at).getTime(),
      )[0]

    if (!activeGeneration) return

    state.generationId = activeGeneration.id
    state.generationStatus = activeGeneration.status

    const eventResult = await api.getGenerationEvents(
      activeGeneration.id,
      0,
      500,
    )

    state.assistantDraft = ''

    for (const event of [...eventResult.items].sort(
      (a, b) => a.sequence_number - b.sequence_number,
    )) {
      applyRecoveredEvent(state, event)
    }

    startRecoveryPolling(state)
  } catch {
    // The conversation history remains available even if recovery fails.
  }
}

async function loadConversation(
  conversationId: string,
): Promise<void> {
  const state = getStateForConversation(conversationId)

  if (state.isLoaded) return
  if (state.loadPromise) return state.loadPromise

  state.isLoadingHistory = true
  state.errorMessage = ''

  state.loadPromise = (async () => {
    try {
      const [conversation, messageResult] = await Promise.all([
        api.getConversation(conversationId),
        api.getMessages(conversationId),
      ])

      if (conversation.id !== conversationId) return

      updateConversationList(conversation)

      state.messages.splice(
        0,
        state.messages.length,
        ...messageResult.items,
      )

      state.isLoaded = true

      if (conversation.status === 'archived') {
        state.errorMessage = 'This conversation is archived.'
      }

      await recoverConversationGeneration(state)
    } catch (error) {
      state.errorMessage =
        error instanceof Error
          ? error.message
          : 'Could not load this conversation.'
    } finally {
      state.isLoadingHistory = false
      state.loadPromise = null
    }
  })()

  return state.loadPromise
}

function moveNewChatState(
  conversationId: string,
): ConversationWorkspaceState {
  const newState = getState(NEW_CHAT_KEY)

  states.delete(NEW_CHAT_KEY)

  newState.conversationId = conversationId
  newState.isLoaded = true

  states.set(conversationId, newState)

  return newState
}

async function createConversationForMessage(
  content: string,
): Promise<Conversation> {
  const conversation = await api.createConversation(
    content.slice(0, 60),
  )

  moveNewChatState(conversation.id)
  updateConversationList(conversation)

  return conversation
}

function handleStreamEvent(
  state: ConversationWorkspaceState,
  conversationId: string,
  event: string,
  payload: Record<string, unknown>,
): void {
  if (state.conversationId !== conversationId) return

  const eventConversationId = payload.conversation_id

  if (
    typeof eventConversationId === 'string' &&
    eventConversationId !== conversationId
  ) {
    return
  }

  if (event === 'generation.started') {
    const id = payload.generation_id

    if (typeof id !== 'string' || !id) return

    if (
      state.generationId &&
      state.generationId !== id
    ) {
      return
    }

    state.generationId = id
    state.generationStatus = 'running'
    return
  }

  const eventGenerationId = payload.generation_id

  if (
    typeof eventGenerationId !== 'string' ||
    !state.generationId ||
    eventGenerationId !== state.generationId
  ) {
    return
  }

  if (event === 'generation.delta') {
    state.assistantDraft += String(payload.content ?? '')
    return
  }

  if (event === 'generation.completed') {
    const message = payload.message as Message | undefined

    if (
      message &&
      message.conversation_id === conversationId
    ) {
      upsertMessage(state, message)
    } else if (state.assistantDraft) {
      const fallback = createOptimisticMessage(
        conversationId,
        'assistant',
        state.assistantDraft,
      )

      fallback.status = 'completed'
      upsertMessage(state, fallback)
    }

    state.assistantDraft = ''
    state.generationStatus = 'completed'
    state.generationError = ''
    state.isSending = false
    state.controller = null
    state.generationRequestId = null
    stopRecoveryPolling(state)

    void refreshConversations()
    return
  }

  if (event === 'generation.failed') {
    state.generationStatus = 'failed'
    state.generationError = String(
      payload.message ?? 'The generation failed.',
    )
    state.isSending = false
    state.controller = null
    state.generationRequestId = null
    stopRecoveryPolling(state)
    return
  }

  if (event === 'generation.cancelled') {
    state.generationStatus = 'cancelled'
    state.isSending = false
    state.controller = null
    state.generationRequestId = null
    stopRecoveryPolling(state)
  }
}


async function sendMessage(
  conversationId: string | null,
  model: Model,
  onConversationCreated?: (id: string) => void,
): Promise<string | null> {
  const initialState = getStateForConversation(conversationId)
  const content = initialState.draft.trim()

  if (!content || !model.id) return null

  if (
    initialState.generationStatus === 'queued' ||
    initialState.generationStatus === 'running'
  ) {
    return null
  }

  initialState.errorMessage = ''
  initialState.generationError = ''
  initialState.assistantDraft = ''
  initialState.generationId = null
  initialState.generationStatus = 'queued'
  initialState.isSending = true
  initialState.draft = ''

  let targetConversationId = conversationId
  let targetState = initialState
  let requestId: string | null = null

  try {
    if (!targetConversationId) {
      const conversation = await createConversationForMessage(content)
      targetConversationId = conversation.id
      targetState = getStateForConversation(targetConversationId)

      onConversationCreated?.(targetConversationId)
    }

    targetState.conversationId = targetConversationId
    targetState.isLoaded = true

    const userMessage = createOptimisticMessage(
      targetConversationId,
      'user',
      content,
    )

    upsertMessage(targetState, userMessage)

    const controller = new AbortController()
    requestId = crypto.randomUUID()

    targetState.controller = controller
    targetState.generationRequestId = requestId
    targetState.isSending = true
    targetState.generationStatus = 'queued'

    await api.streamGeneration(
      targetConversationId,
      {
        message: content,
        model_id: model.id,
        temperature: 0.7,
        max_output_tokens: model.max_output_tokens || 1024,
      },
      controller.signal,
      (event, payload) => {
        if (targetState.generationRequestId !== requestId) return
        if (targetConversationId === null) return
        
        handleStreamEvent(
          targetState,
          targetConversationId,
          event,
          payload,
        )
      },
    )

    if (
      targetState.generationRequestId === requestId &&
      !isTerminalStatus(
        targetState.generationStatus as GenerationStatus,
      )
    ) {
      targetState.generationStatus = 'failed'
      targetState.generationError =
        'The response stream ended without a terminal event.'
    }

    return targetConversationId
  } catch (error) {
    if (requestId && targetState.generationRequestId !== requestId) {
      return targetConversationId
    }

    if (
      error instanceof DOMException &&
      error.name === 'AbortError'
    ) {
      targetState.generationStatus = 'cancelled'
    } else {
      targetState.generationStatus = 'failed'
      targetState.generationError =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : 'Unable to generate a response.'
    }

    return targetConversationId
  } finally {
    if (
      !requestId ||
      targetState.generationRequestId === requestId
    ) {
      targetState.isSending = false
      targetState.controller = null
      targetState.generationRequestId = null

      if (targetState.generationStatus === 'queued') {
        targetState.generationStatus = 'failed'
        targetState.generationError =
          'Generation ended before it started.'
      }
    }
  }
}


async function stopGeneration(
  conversationId: string,
): Promise<void> {
  const state = getStateForConversation(conversationId)
  const generationId = state.generationId

  if (
    state.generationStatus !== 'running' &&
    state.generationStatus !== 'queued'
  ) {
    return
  }

  state.generationStatus = 'cancelled'
  state.isSending = false

  // Abort only this conversation's stream.
  state.controller?.abort()

  if (generationId) {
    try {
      await api.cancelGeneration(generationId)
    } catch {
      // The disconnected stream also triggers backend cancellation.
    }
  }

  state.controller = null
  state.generationRequestId = null
  stopRecoveryPolling(state)
}

async function retryGeneration(
  conversationId: string,
  model: Model,
): Promise<void> {
  const state = getStateForConversation(conversationId)

  const previousUserMessage = [...state.messages]
    .reverse()
    .find((message) => message.role === 'user')

  if (!previousUserMessage) {
    state.generationError = 'No previous user message is available to retry.'
    return
  }

  state.draft = previousUserMessage.content
  await sendMessage(conversationId, model)
}

async function loadInitialConversations(): Promise<void> {
  await refreshConversations()
}

function disposeWorkspace(): void {
  for (const state of states.values()) {
    stopRecoveryPolling(state)

    if (state.controller) {
      const generationId = state.generationId

      state.controller.abort()

      if (generationId) {
        void api.cancelGeneration(generationId).catch(() => undefined)
      }

      state.controller = null
      state.isSending = false
    }
  }
}

export function useChatWorkspace() {
  const newChatState = getState(NEW_CHAT_KEY)

  return {
    conversations,
    newChatState,
    getStateForConversation,
    loadConversation,
    loadInitialConversations,
    refreshConversations,
    sendMessage,
    stopGeneration,
    retryGeneration,
    disposeWorkspace,
    isGenerating: (state: ConversationWorkspaceState) =>
      computed(
        () =>
          state.generationStatus === 'queued' ||
          state.generationStatus === 'running',
      ),
  }
}
