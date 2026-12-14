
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

export type BackendConnectionStatus =
  | 'checking'
  | 'online'
  | 'offline'
