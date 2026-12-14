
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from './api'

describe('API service', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('returns the configured API base URL', () => {
    expect(api.getBaseUrl()).toBe('http://localhost:8000')
  })

  it('retrieves backend health information', async () => {
    const healthResponse = {
      status: 'ok',
      application: 'Root AI API',
      version: '0.0.1',
      environment: 'development',
    }

    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(healthResponse), {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
        },
      }),
    )

    vi.stubGlobal('fetch', fetchMock)

    const result = await api.getHealth()

    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/health',
      expect.objectContaining({
        method: 'GET',
        headers: {
          Accept: 'application/json',
        },
      }),
    )

    expect(result).toEqual(healthResponse)
  })

  it('throws an error when the backend returns an unsuccessful response', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response('Internal Server Error', {
          status: 500,
          statusText: 'Internal Server Error',
        }),
      ),
    )

    await expect(api.getHealth()).rejects.toThrow(
      'API request failed: 500 Internal Server Error',
    )
  })
})
