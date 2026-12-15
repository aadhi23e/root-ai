
import { computed, reactive } from 'vue'

import { ApiError, api } from '@/services/api'

import type {
  Conversation,
  GenerationEvent,
  GenerationResponse,
  GenerationStatus,
  Message,
  Model,
} from '@/types/api'

const NEW_CHAT_KEY = '__new_chat__'
const RECOVERY_INTERVAL_MS = 1500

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
  isStopping: boolean

  errorMessage: string
  generationError: string

  controller: AbortController | null
  loadPromise: Promise<void> | null
  generationRequestId: string | null

  recoveryTimer: ReturnType<typeof setInterval> | null
  lastEventSequence: number
  isRecovering: boolean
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
    isStopping: false,

    errorMessage: '',
    generationError: '',

    controller: null,
    loadPromise: null,
    generationRequestId: null,

    recoveryTimer: null,
    lastEventSequence: 0,
    isRecovering: false,
  }) as ConversationWorkspaceState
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

function sortMessages(messages: Message[]): void {
  const roleOrder: Record<string, number> = {
    system: 0,
    user: 1,
    assistant: 2,
    tool: 3,
  }

  messages.sort((a, b) => {
    const timeDifference =
      new Date(a.created_at).getTime() -
      new Date(b.created_at).getTime()

    if (timeDifference !== 0) {
      return timeDifference
    }

    const roleDifference =
      (roleOrder[a.role] ?? 4) -
      (roleOrder[b.role] ?? 4)

    if (roleDifference !== 0) {
      return roleDifference
    }

    return a.id.localeCompare(b.id)
  })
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

  sortMessages(state.messages)
}

function createOptimisticMessage(
  conversationId: string,
  role: 'user',
  content: string,
): Message {
  const now = new Date().toISOString()

  return {
    id: `optimistic-${crypto.randomUUID()}`,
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

async function refreshMessages(
  state: ConversationWorkspaceState,
): Promise<void> {
  if (!state.conversationId) return

  const result = await api.getMessages(state.conversationId)

  state.messages.splice(
    0,
    state.messages.length,
    ...result.items,
  )

  state.isLoaded = true
}

function stopRecoveryPolling(
  state: ConversationWorkspaceState,
): void {
  if (state.recoveryTimer) {
    clearInterval(state.recoveryTimer)
    state.recoveryTimer = null
  }

  state.isRecovering = false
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

  state.lastEventSequence = Math.max(
    state.lastEventSequence,
    event.sequence_number,
  )
}

async function reconcileGeneration(
  state: ConversationWorkspaceState,
  generation: GenerationResponse,
): Promise<void> {
  state.generationStatus = generation.status

  if (generation.status === 'failed') {
    state.generationError =
      generation.error_message ?? 'The generation failed.'
  } else if (generation.status === 'cancelled') {
    state.generationError = ''
  } else if (generation.status === 'completed') {
    state.generationError = ''
  }

  if (isTerminalStatus(generation.status)) {
    stopRecoveryPolling(state)

    try {
      await refreshMessages(state)
    } catch {
      // Preserve the current view if reconciliation cannot reach the API.
    }

    void refreshConversations()
  }
}

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, milliseconds)
  })
}


async function waitForGenerationToFinish(
  state: ConversationWorkspaceState,
  initialGenerationId: string | null,
  timeoutMs = 10_000,
): Promise<boolean> {
  const startedAt = Date.now()

  let generationId = initialGenerationId
  let cancellationRequested = false

  while (Date.now() - startedAt < timeoutMs) {
    if (!isStateGenerating(state)) {
      return true
    }

    if (!state.conversationId) {
      return false
    }

    generationId ??= state.generationId

    if (!generationId) {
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

        if (activeGeneration) {
          generationId = activeGeneration.id
          state.generationId = generationId
        }
      } catch {
        // Keep waiting while the generation is being established.
      }
    }

    if (generationId) {
      if (!cancellationRequested) {
        cancellationRequested = true

        try {
          await api.cancelGeneration(generationId)
        } catch {
          // The generation may have completed before cancellation.
        }
      }

      try {
        const generation = await api.getGeneration(generationId)

        if (isTerminalStatus(generation.status)) {
          await reconcileGeneration(state, generation)
          return true
        }
      } catch {
        // A failed status lookup does not confirm cancellation.
      }
    }

    await delay(250)
  }

  return false
}

async function refreshRecoveredGeneration(
  state: ConversationWorkspaceState,
): Promise<void> {
  const generationId = state.generationId

  if (
    !generationId ||
    !state.conversationId ||
    state.isRecovering
  ) {
    return
  }

  state.isRecovering = true

  try {
    const [eventResult, generation] = await Promise.all([
      api.getGenerationEvents(
        generationId,
        state.lastEventSequence,
        100,
      ),
      api.getGeneration(generationId),
    ])

    if (
      generation.conversation_id !== state.conversationId ||
      generation.id !== state.generationId
    ) {
      stopRecoveryPolling(state)
      return
    }

    const newEvents = [...eventResult.items].sort(
      (a, b) => a.sequence_number - b.sequence_number,
    )

    for (const event of newEvents) {
      applyRecoveredEvent(state, event)
    }

    await reconcileGeneration(state, generation)
  } catch {
    // Recovery is best-effort. The persisted conversation remains available.
  } finally {
    state.isRecovering = false
  }
}

function startRecoveryPolling(
  state: ConversationWorkspaceState,
): void {
  stopRecoveryPolling(state)

  state.recoveryTimer = setInterval(() => {
    void refreshRecoveredGeneration(state)
  }, RECOVERY_INTERVAL_MS)
}

async function recoverConversationGeneration(
  state: ConversationWorkspaceState,
): Promise<void> {
  if (!state.conversationId || state.controller) return

  try {
    const result = await api.getConversationGenerations(
      state.conversationId,
    )

    const latestGeneration = [...result.items].sort(
      (a, b) =>
        new Date(b.created_at).getTime() -
        new Date(a.created_at).getTime(),
    )[0]

    if (!latestGeneration) return

    state.generationId = latestGeneration.id
    state.generationStatus = latestGeneration.status
    state.generationError =
      latestGeneration.status === 'failed'
        ? latestGeneration.error_message ?? 'The generation failed.'
        : ''

    state.assistantDraft = ''
    state.lastEventSequence = 0

    if (!isActiveStatus(latestGeneration.status)) {
      return
    }

    const eventResult = await api.getGenerationEvents(
      latestGeneration.id,
      0,
      500,
    )

    const events = [...eventResult.items].sort(
      (a, b) => a.sequence_number - b.sequence_number,
    )

    for (const event of events) {
      applyRecoveredEvent(state, event)
    }

    startRecoveryPolling(state)
  } catch {
    // Conversation history remains available if recovery fails.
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

async function reconcileAfterStream(
  state: ConversationWorkspaceState,
): Promise<void> {
  try {
    await refreshMessages(state)

    // The database now contains the authoritative assistant response.
    // Clear the streamed copy so it cannot be rendered a second time.
    state.assistantDraft = ''
  } catch {
    // Keep the streamed response visible if the refresh fails.
  }

  void refreshConversations()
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

    if (state.generationId && state.generationId !== id) {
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
      typeof message === 'object' &&
      message.conversation_id === conversationId
    ) {
      upsertMessage(state, message)
    }

    state.assistantDraft = ''
    state.generationStatus = 'completed'
    state.generationError = ''
    state.isSending = false

    stopRecoveryPolling(state)

    void reconcileAfterStream(state)
    return
  }

  if (event === 'generation.failed') {
    state.generationStatus = 'failed'
    state.generationError = String(
      payload.message ??
        payload.message_text ??
        'The generation failed.',
    )
    state.isSending = false

    stopRecoveryPolling(state)

    void reconcileAfterStream(state)
    return
  }

  if (event === 'generation.cancelled') {
    state.generationStatus = 'cancelled'
    state.generationError = ''
    state.isSending = false

    stopRecoveryPolling(state)

    void reconcileAfterStream(state)
  }
}

function isStateGenerating(
  state: ConversationWorkspaceState,
): boolean {
  return (
    state.generationStatus === 'queued' ||
    state.generationStatus === 'running'
  )
}

async function runGenerationStream(
  state: ConversationWorkspaceState,
  conversationId: string,
  requestId: string,
  controller: AbortController,
  stream: (
    signal: AbortSignal,
    onEvent: (
      event: string,
      payload: Record<string, unknown>,
    ) => void,
  ) => Promise<void>,
): Promise<void> {
  try {
    await stream(
      controller.signal,
      (event, payload) => {
        if (state.generationRequestId !== requestId) return

        handleStreamEvent(
          state,
          conversationId,
          event,
          payload,
        )
      },
    )

    if (
      state.generationRequestId === requestId &&
      !isTerminalStatus(
        state.generationStatus as GenerationStatus,
      )
    ) {
      if (state.generationId) {
        try {
          const generation = await api.getGeneration(
            state.generationId,
          )

          await reconcileGeneration(state, generation)
        } catch {
          state.generationStatus = 'failed'
          state.generationError =
            'The response stream ended unexpectedly.'
        }
      } else {
        state.generationStatus = 'failed'
        state.generationError =
          'The response stream ended before generation started.'
      }
    }
  } catch (error) {
    if (state.generationRequestId !== requestId) return

    if (
      error instanceof DOMException &&
      error.name === 'AbortError'
    ) {
      if (isActiveStatus(
        state.generationStatus as GenerationStatus,
      )) {
        state.generationStatus = 'cancelled'
      }
    } else {
      state.generationStatus = 'failed'
      state.generationError =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : 'Unable to generate a response.'
    }

    await reconcileAfterStream(state)
  } finally {
    if (state.generationRequestId === requestId) {
      state.isSending = false
      state.controller = null
      state.generationRequestId = null

      if (state.generationStatus === 'queued') {
        state.generationStatus = 'failed'
        state.generationError =
          'Generation ended before it started.'
      }
    }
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
  if (isStateGenerating(initialState)) return null

  const requestId = crypto.randomUUID()

  initialState.generationRequestId = requestId
  initialState.errorMessage = ''
  initialState.generationError = ''
  initialState.assistantDraft = ''
  initialState.generationId = null
  initialState.lastEventSequence = 0
  initialState.generationStatus = 'queued'
  initialState.isSending = true
  initialState.draft = ''

  let targetConversationId = conversationId
  let targetState = initialState

  try {
    if (!targetConversationId) {
      const conversation = await createConversationForMessage(content)

      targetConversationId = conversation.id
      targetState = getStateForConversation(targetConversationId)

      onConversationCreated?.(targetConversationId)
    }

    if (targetState.generationRequestId !== requestId) {
      return targetConversationId
    }

    targetState.conversationId = targetConversationId
    targetState.isLoaded = true

    // This is temporary UI state only. The backend generation endpoint
    // creates and persists the actual user message.
    upsertMessage(
      targetState,
      createOptimisticMessage(
        targetConversationId,
        'user',
        content,
      ),
    )

    const controller = new AbortController()

    targetState.controller = controller
    targetState.generationRequestId = requestId
    targetState.isSending = true
    targetState.generationStatus = 'queued'

    await runGenerationStream(
      targetState,
      targetConversationId,
      requestId,
      controller,
      (signal, onEvent) =>
        api.streamGeneration(
          targetConversationId!,
          {
            message: content,
            model_id: model.id,
            temperature: 0.7,
            max_output_tokens: model.max_output_tokens || 1024,
          },
          signal,
          onEvent,
        ),
    )

    return targetConversationId
  } catch (error) {
    if (targetState.generationRequestId === requestId) {
      targetState.generationStatus = 'failed'
      targetState.generationError =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : 'Unable to start generation.'

      targetState.isSending = false
      targetState.controller = null
      targetState.generationRequestId = null

      if (targetConversationId) {
        await reconcileAfterStream(targetState)
      }
    }

    return targetConversationId
  }
}

async function stopGeneration(
  conversationId: string,
): Promise<void> {
  const state = getStateForConversation(conversationId)

  if (!isStateGenerating(state) || state.isStopping) {
    return
  }

  const controller = state.controller

  state.isStopping = true
  state.generationError = ''

  try {
    const stopped = await waitForGenerationToFinish(
      state,
      state.generationId,
    )

    if (!stopped) {
      state.generationError =
        'The backend has not confirmed that generation stopped. Please try again.'
      return
    }

    // Disconnect only after the backend confirms a terminal state.
    controller?.abort()

    // Preserve completed and failed statuses.
    if (isStateGenerating(state)) {
      state.generationStatus = 'cancelled'
    }

    state.isSending = false
    state.controller = null
    state.generationRequestId = null

    stopRecoveryPolling(state)

    await reconcileAfterStream(state)
  } catch (error) {
    state.generationError =
      error instanceof Error
        ? `Could not stop generation: ${error.message}`
        : 'Could not confirm generation cancellation.'
  } finally {
    state.isStopping = false
  }
}

async function retryGeneration(
  conversationId: string,
): Promise<void> {
  const state = getStateForConversation(conversationId)
  const previousGenerationId = state.generationId

  if (
    !previousGenerationId ||
    state.generationStatus !== 'failed' ||
    isStateGenerating(state) ||
    state.isStopping
  ) {
    return
  }

  const requestId = crypto.randomUUID()
  const controller = new AbortController()

  state.generationRequestId = requestId
  state.controller = controller
  state.generationId = null
  state.lastEventSequence = 0
  state.assistantDraft = ''
  state.generationError = ''
  state.generationStatus = 'queued'
  state.isSending = true

  await runGenerationStream(
    state,
    conversationId,
    requestId,
    controller,
    (signal, onEvent) =>
      api.retryGeneration(
        previousGenerationId,
        signal,
        onEvent,
      ),
  )
}

async function loadInitialConversations(): Promise<void> {
  await refreshConversations()
}

function disposeWorkspace(): void {
  for (const state of states.values()) {
    stopRecoveryPolling(state)

    if (state.controller) {
      const generationId = state.generationId

      if (generationId) {
        void api.cancelGeneration(generationId).catch(() => undefined)
      }

      state.controller.abort()
      state.controller = null
      state.isSending = false
      state.generationRequestId = null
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
      computed(() => isStateGenerating(state)),
  }
}
