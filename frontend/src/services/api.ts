
import type {
  ApiErrorResponse,
  CollectionResponse,
  Conversation,
  ConversationGenerationListResponse,
  GenerationEventListResponse,
  GenerationRequest,
  GenerationResponse,
  HealthResponse,
  LoginRequest,
  Message,
  Model,
  PaginatedResponse,
  Provider,
  RegisterRequest,
  TokenResponse,
  User,
} from '@/types/api'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '')

const REQUEST_TIMEOUT_MS = 15_000

export const TOKEN_STORAGE_KEY = 'root-ai-access-token'

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: ApiErrorResponse['error']

  constructor(
    message: string,
    status: number,
    code = 'api_error',
    details?: ApiErrorResponse['error'],
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  authenticated?: boolean
  signal?: AbortSignal
}

export type StreamEventHandler = (
  event: string,
  payload: Record<string, unknown>,
) => void

function getErrorFromPayload(
  payload: unknown,
  status: number,
): ApiError {
  const errorPayload = payload as ApiErrorResponse | null

  return new ApiError(
    errorPayload?.error?.message ??
      `Request failed with status ${status}.`,
    status,
    errorPayload?.error?.code ?? 'api_error',
    errorPayload?.error,
  )
}

async function request<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers({
    Accept: 'application/json',
  })

  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  if (options.authenticated ?? true) {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY)

    if (!token) {
      throw new ApiError(
        'Your session has expired. Please sign in again.',
        401,
        'authentication_required',
      )
    }

    headers.set('Authorization', `Bearer ${token}`)
  }

  const controller = new AbortController()

  const timeout = setTimeout(
    () => controller.abort(),
    REQUEST_TIMEOUT_MS,
  )

  const abortFromCaller = () => controller.abort()

  options.signal?.addEventListener('abort', abortFromCaller)

  if (options.signal?.aborted) {
    controller.abort()
  }

  try {
    let response: Response

    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        method: options.method ?? 'GET',
        headers,
        body:
          options.body === undefined
            ? undefined
            : JSON.stringify(options.body),
        signal: controller.signal,
      })
    } catch (cause) {
      if (options.signal?.aborted) {
        throw new DOMException('Request aborted.', 'AbortError')
      }

      if (cause instanceof Error && cause.name === 'AbortError') {
        throw new ApiError(
          'The backend request timed out.',
          0,
          'request_timeout',
        )
      }

      throw new ApiError(
        'Cannot connect to the Root AI backend. Make sure the backend server is running.',
        0,
        'backend_unavailable',
      )
    }

    if (response.status === 204) {
      return undefined as T
    }

    const contentType = response.headers.get('content-type')

    const payload = contentType?.includes('application/json')
      ? await response.json().catch(() => null)
      : null

    if (!response.ok) {
      throw getErrorFromPayload(payload, response.status)
    }

    return payload as T
  } finally {
    clearTimeout(timeout)
    options.signal?.removeEventListener('abort', abortFromCaller)
  }
}

async function streamRequest(
  path: string,
  signal: AbortSignal,
  onEvent: StreamEventHandler,
  body?: unknown,
): Promise<void> {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY)

  if (!token) {
    throw new ApiError(
      'Your session has expired. Please sign in again.',
      401,
      'authentication_required',
    )
  }

  const headers = new Headers({
    Accept: 'text/event-stream',
    Authorization: `Bearer ${token}`,
  })

  if (body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  headers.set('Idempotency-Key', crypto.randomUUID())

  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: 'POST',
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch (cause) {
    if (signal.aborted) {
      throw new DOMException('Generation aborted.', 'AbortError')
    }

    if (cause instanceof Error && cause.name === 'AbortError') {
      throw new DOMException('Generation aborted.', 'AbortError')
    }

    throw new ApiError(
      'Cannot connect to the Root AI backend.',
      0,
      'backend_unavailable',
    )
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw getErrorFromPayload(payload, response.status)
  }

  if (!response.body) {
    throw new ApiError(
      'The backend did not return a streaming response.',
      0,
      'stream_unavailable',
    )
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()

  let buffer = ''

  function processEvent(block: string): void {
    let event = 'message'
    const dataLines: string[] = []

    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith('event:')) {
        event = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart())
      }
    }

    if (dataLines.length === 0) return

    try {
      const payload = JSON.parse(
        dataLines.join('\n'),
      ) as Record<string, unknown>

      onEvent(event, payload)
    } catch {
      // Ignore malformed events without terminating the stream.
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, { stream: true })

      const blocks = buffer.split(/\r?\n\r?\n/)

      buffer = blocks.pop() ?? ''

      for (const block of blocks) {
        processEvent(block)
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      processEvent(buffer)
    }
  } catch (cause) {
    if (signal.aborted) {
      throw new DOMException('Generation aborted.', 'AbortError')
    }

    throw cause
  } finally {
    if (signal.aborted) {
      await reader.cancel().catch(() => undefined)
    }

    reader.releaseLock()
  }
}

async function streamGeneration(
  conversationId: string,
  data: GenerationRequest,
  signal: AbortSignal,
  onEvent: StreamEventHandler,
): Promise<void> {
  return streamRequest(
    `/api/v1/conversations/${encodeURIComponent(conversationId)}/generations/stream`,
    signal,
    onEvent,
    data,
  )
}

async function streamRetryGeneration(
  generationId: string,
  signal: AbortSignal,
  onEvent: StreamEventHandler,
): Promise<void> {
  return streamRequest(
    `/api/v1/generations/${encodeURIComponent(generationId)}/retry`,
    signal,
    onEvent,
  )
}

export const api = {
  getBaseUrl(): string {
    return API_BASE_URL
  },

  get<T>(path: string, authenticated = true): Promise<T> {
    return request<T>(path, {
      method: 'GET',
      authenticated,
    })
  },

  post<T>(
    path: string,
    body?: unknown,
    authenticated = true,
  ): Promise<T> {
    return request<T>(path, {
      method: 'POST',
      body,
      authenticated,
    })
  },

  patch<T>(
    path: string,
    body: unknown,
    authenticated = true,
  ): Promise<T> {
    return request<T>(path, {
      method: 'PATCH',
      body,
      authenticated,
    })
  },

  delete<T>(path: string, authenticated = true): Promise<T> {
    return request<T>(path, {
      method: 'DELETE',
      authenticated,
    })
  },

  getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/v1/health', {
      authenticated: false,
    })
  },

  register(data: RegisterRequest): Promise<User> {
    return request<User>('/api/v1/auth/register', {
      method: 'POST',
      body: data,
      authenticated: false,
    })
  },

  login(data: LoginRequest): Promise<TokenResponse> {
    return request<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: data,
      authenticated: false,
    })
  },

  getCurrentUser(): Promise<User> {
    return request<User>('/api/v1/auth/me')
  },

  getConversations(): Promise<PaginatedResponse<Conversation>> {
    return request('/api/v1/conversations?limit=100&offset=0')
  },

  createConversation(title: string): Promise<Conversation> {
    return request('/api/v1/conversations', {
      method: 'POST',
      body: { title },
    })
  },

  deleteConversation: (conversationId: string) =>
  request<void>(
    `/api/v1/conversations/${conversationId}`,
    {
      method: 'DELETE',
    },
  ),

  getConversation(id: string): Promise<Conversation> {
    return request(`/api/v1/conversations/${encodeURIComponent(id)}`)
  },

  getMessages(
    conversationId: string,
  ): Promise<PaginatedResponse<Message>> {
    return request(
      `/api/v1/conversations/${encodeURIComponent(conversationId)}/messages?limit=100&offset=0`,
    )
  },

  getProviders(): Promise<CollectionResponse<Provider>> {
    return request('/api/v1/providers')
  },

  getModels(): Promise<CollectionResponse<Model>> {
    return request('/api/v1/models?enabled_only=true')
  },

  streamGeneration,

  getGeneration(
    generationId: string,
  ): Promise<GenerationResponse> {
    return request(
      `/api/v1/generations/${encodeURIComponent(generationId)}`,
    )
  },

  getGenerationEvents(
    generationId: string,
    afterSequence = 0,
    limit = 100,
  ): Promise<GenerationEventListResponse> {
    return request(
      `/api/v1/generations/${encodeURIComponent(generationId)}/events?after_sequence=${afterSequence}&limit=${limit}`,
    )
  },

  getConversationGenerations(
    conversationId: string,
  ): Promise<ConversationGenerationListResponse> {
    return request(
      `/api/v1/conversations/${encodeURIComponent(conversationId)}/generations`,
    )
  },

  cancelGeneration(generationId: string): Promise<unknown> {
    return request(
      `/api/v1/generations/${encodeURIComponent(generationId)}/cancel`,
      {
        method: 'POST',
      },
    )
  },

  retryGeneration(
    generationId: string,
    signal: AbortSignal,
    onEvent: StreamEventHandler,
  ): Promise<void> {
    return streamRetryGeneration(generationId, signal, onEvent)
  },
}
