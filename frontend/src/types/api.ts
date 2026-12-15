
export interface HealthResponse {
  status: 'ok'
  application: string
  version: string
  environment: string
}

export interface ReadinessResponse {
  status: 'ready'
}

export interface LivenessResponse {
  status: 'alive'
}

export type BackendConnectionStatus = 'checking' | 'online' | 'offline'

export interface ApiErrorResponse {
  error?: {
    code?: string
    message?: string
    details?: Array<{
      field?: string
      message?: string
    }>
    request_id?: string
  }
}

export interface User {
  id: string
  email: string
  display_name: string
  is_active: boolean
}

export interface RegisterRequest {
  email: string
  password: string
  display_name: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
}

export type ConversationStatus = 'active' | 'archived'

export interface Conversation {
  id: string
  title: string
  status: ConversationStatus
  last_message_at: string | null
  created_at: string
  updated_at: string
}

export type MessageRole = 'system' | 'user' | 'assistant' | 'tool'

export type MessageStatus =
  | 'pending'
  | 'completed'
  | 'failed'
  | 'superseded'

export interface Message {
  id: string
  conversation_id: string
  role: MessageRole
  content: string
  status: MessageStatus
  parent_message_id: string | null
  edited_at: string | null
  created_at: string
  updated_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface Provider {
  id: string
  name: string
  provider_type: string
  adapter_key: string
  is_enabled: boolean
  created_at: string
  updated_at: string
}

export interface Model {
  id: string
  provider_id: string
  model_identifier: string
  display_name: string
  context_window: number | null
  max_output_tokens: number
  supports_streaming: boolean
  supports_tools: boolean
  supports_vision: boolean
  supports_reasoning: boolean
  is_enabled: boolean
  model_metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface GenerationRequest {
  message: string
  model_id: string
  temperature: number
  max_output_tokens: number
}

export type GenerationStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'failed'
  | 'cancelled'

export interface GenerationResponse {
  id: string
  user_id: string
  conversation_id: string
  status: GenerationStatus
  model_id: string
  provider_id: string
  user_message_id: string | null
  assistant_message_id: string | null
  input_tokens: number | null
  output_tokens: number | null
  error_code: string | null
  error_message: string | null
  started_at: string | null
  first_token_at: string | null
  completed_at: string | null
  time_to_first_token_ms: number | null
  duration_ms: number | null
  created_at: string
  updated_at?: string
}

export interface GenerationEvent {
  id: string
  generation_id: string
  sequence_number: number
  event_type: string
  payload: Record<string, unknown>
  created_at: string
}

export interface GenerationEventListResponse {
  items: GenerationEvent[]
  total: number
  limit?: number
  offset?: number
}

export interface ConversationGenerationListResponse {
  items: GenerationResponse[]
  total: number
}

export interface GenerationStreamEvent {
  generation_id?: string
  conversation_id?: string
  content?: string
  message?: Message | string
  usage?: Record<string, unknown>
  metrics?: Record<string, unknown>
  finish_reason?: string
  code?: string
  message_text?: string
  duration_ms?: number
}

export interface CollectionResponse<T> {
  items: T[]
  total: number
}
