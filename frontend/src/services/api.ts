import type {
  ApiErrorResponse,
  HealthResponse,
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

  if (options.authenticated) {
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
      if (cause instanceof Error && cause.name === 'AbortError') {
        throw new ApiError(
          'The backend request timed out or was cancelled.',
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

    const contentType = response.headers.get('content-type')
    const payload =
      contentType?.includes('application/json')
        ? await response.json().catch(() => null)
        : null

    if (!response.ok) {
      const errorPayload = payload as ApiErrorResponse | null

      throw new ApiError(
        errorPayload?.error?.message ??
          `Request failed with status ${response.status}.`,
        response.status,
        errorPayload?.error?.code ?? 'api_error',
        errorPayload?.error,
      )
    }

    return payload as T
  } finally {
    clearTimeout(timeout)
    options.signal?.removeEventListener('abort', abortFromCaller)
  }
}

export const api = {
  getBaseUrl(): string {
    return API_BASE_URL
  },

  getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/v1/health')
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
}