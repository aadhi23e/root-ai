import { computed, ref } from 'vue'
import { ApiError, TOKEN_STORAGE_KEY } from '@/services/api'
import { authService } from '@/services/auth'
import type {
  LoginRequest,
  RegisterRequest,
  User,
} from '@/types/auth'

const token = ref<string | null>(
  localStorage.getItem(TOKEN_STORAGE_KEY),
)

const user = ref<User | null>(null)
const isLoading = ref(false)
const initialized = ref(false)

const isAuthenticated = computed(() => token.value !== null)

function saveToken(value: string): void {
  token.value = value
  localStorage.setItem(TOKEN_STORAGE_KEY, value)
}

function clearSession(): void {
  token.value = null
  user.value = null
  localStorage.removeItem(TOKEN_STORAGE_KEY)
}

async function login(data: LoginRequest): Promise<void> {
  isLoading.value = true

  try {
    const response = await authService.login(data)

    saveToken(response.access_token)

    user.value = await authService.getCurrentUser()
    initialized.value = true
  } finally {
    isLoading.value = false
  }
}

async function register(data: RegisterRequest): Promise<User> {
  isLoading.value = true

  try {
    return await authService.register(data)
  } finally {
    isLoading.value = false
  }
}

async function initialize(): Promise<boolean> {
  if (initialized.value) {
    return isAuthenticated.value
  }

  initialized.value = true

  if (!token.value) {
    return false
  }

  try {
    user.value = await authService.getCurrentUser()
    return true
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      clearSession()
      return false
    }

    // Preserve the token if the backend is temporarily unavailable.
    // The user can retry when the backend becomes available.
    return true
  }
}

function logout(): void {
  clearSession()
  initialized.value = true
}

export function useAuth() {
  return {
    token,
    user,
    isLoading,
    isAuthenticated,
    login,
    register,
    initialize,
    logout,
  }
}