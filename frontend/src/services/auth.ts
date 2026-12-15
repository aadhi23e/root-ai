import { api } from '@/services/api'
import type {
  LoginRequest,
  RegisterRequest,
  TokenResponse,
  User,
} from '@/types/auth'

export const authService = {
  login(data: LoginRequest): Promise<TokenResponse> {
    return api.post<TokenResponse>(
      '/api/v1/auth/login',
      data,
      false,
    )
  },

  register(data: RegisterRequest): Promise<User> {
    return api.post<User>(
      '/api/v1/auth/register',
      data,
      false,
    )
  },

  getCurrentUser(): Promise<User> {
    return api.get<User>('/api/v1/auth/me')
  },
}