
import { computed, ref } from 'vue'
import { api, ApiError, TOKEN_STORAGE_KEY } from '@/services/api'
import type { User } from '@/types/api'

const token = ref<string | null>(localStorage.getItem(TOKEN_STORAGE_KEY))
const user = ref<User | null>(null)
const isLoading = ref(false)
const isInitialized = ref(false)

let initialization: Promise<void> | null = null

function saveToken(value: string | null): void {
  token.value = value

  if (value) {
    localStorage.setItem(TOKEN_STORAGE_KEY, value)
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  }
}

async function initialize(): Promise<void> {
  if (isInitialized.value) return
  if (initialization) return initialization

  initialization = (async () => {
    if (!token.value) {
      user.value = null
      isInitialized.value = true
      return
    }

    try {
      user.value = await api.getCurrentUser()
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        saveToken(null)
        user.value = null
      }
      // Keep the token when the backend is temporarily unreachable.
    } finally {
      isInitialized.value = true
      initialization = null
    }
  })()

  return initialization
}

async function login(credentials: {
  email: string
  password: string
}): Promise<void> {
  isLoading.value = true

  try {
    const result = await api.login(credentials)
    saveToken(result.access_token)

    try {
      user.value = await api.getCurrentUser()
    } catch (error) {
      saveToken(null)
      user.value = null
      throw error
    }

    isInitialized.value = true
  } finally {
    isLoading.value = false
  }
}

async function register(data: {
  email: string
  password: string
  display_name: string
}): Promise<User> {
  isLoading.value = true

  try {
    return await api.register(data)
  } finally {
    isLoading.value = false
  }
}

function logout(): void {
  saveToken(null)
  user.value = null
  isInitialized.value = true
}

export function useAuth() {
  return {
    token: computed(() => token.value),
    user: computed(() => user.value),
    isLoading: computed(() => isLoading.value),
    isAuthenticated: computed(() => Boolean(token.value)),
    initialize,
    login,
    register,
    logout,
  }
}
