
import {
  inject,
  onMounted,
  onUnmounted,
  provide,
  ref,
  type InjectionKey,
} from 'vue'
import { api } from '@/services/api'
import type {
  BackendConnectionStatus,
  HealthResponse,
} from '@/types/api'

const POLLING_INTERVAL_MS = 30_000

export function useBackendStatus() {
  const status = ref<BackendConnectionStatus>('checking')
  const health = ref<HealthResponse | null>(null)
  const lastChecked = ref<Date | null>(null)
  const error = ref<string | null>(null)

  let pollingInterval: ReturnType<typeof setInterval> | undefined
  let requestInProgress = false

  async function checkConnection(): Promise<void> {
    if (requestInProgress) return

    requestInProgress = true
    error.value = null

    if (!health.value) {
      status.value = 'checking'
    }

    try {
      const response = await api.getHealth()

      health.value = response
      status.value = 'online'
    } catch (cause) {
      health.value = null
      status.value = 'offline'
      error.value =
        cause instanceof Error
          ? cause.message
          : 'Unable to connect to the backend.'
    } finally {
      lastChecked.value = new Date()
      requestInProgress = false
    }
  }

  onMounted(() => {
    void checkConnection()

    pollingInterval = setInterval(() => {
      void checkConnection()
    }, POLLING_INTERVAL_MS)
  })

  onUnmounted(() => {
    if (pollingInterval !== undefined) {
      clearInterval(pollingInterval)
    }
  })

  return {
    status,
    health,
    lastChecked,
    error,
    checkConnection,
  }
}

export type BackendMonitor = ReturnType<typeof useBackendStatus>

export const backendMonitorKey: InjectionKey<BackendMonitor> =
  Symbol('backend-monitor')

export function provideBackendMonitor(): BackendMonitor {
  const monitor = useBackendStatus()
  provide(backendMonitorKey, monitor)
  return monitor
}

export function useSharedBackendMonitor(): BackendMonitor {
  const monitor = inject(backendMonitorKey)

  if (!monitor) {
    throw new Error('Backend monitor was not provided by the application.')
  }

  return monitor
}
