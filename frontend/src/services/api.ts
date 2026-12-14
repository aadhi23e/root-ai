
import type { HealthResponse } from '@/types/api'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '')

const REQUEST_TIMEOUT_MS = 5000

async function request<T>(path: string): Promise<T> {
  const controller = new AbortController()
  const timeout = setTimeout(
    () => controller.abort(),
    REQUEST_TIMEOUT_MS,
  )

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
      signal: controller.signal,
    })

    if (!response.ok) {
      throw new Error(
        `API request failed: ${response.status} ${response.statusText}`,
      )
    }

    return (await response.json()) as T
  } finally {
    clearTimeout(timeout)
  }
}

export const api = {
  getBaseUrl(): string {
    return API_BASE_URL
  },

  getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/v1/health')
  },
}
