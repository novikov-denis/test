export interface User {
  id: number
  telegram_id: number
  username: string | null
  first_name: string | null
  last_name: string | null
  role: string | null
  is_active: boolean
  notifications_enabled: boolean
  created_at: string
  updated_at: string | null
  group_ids: number[]
}

export interface Group {
  id: number
  name: string
  description: string | null
  group_type: string | null
  is_active: boolean
  created_at: string
  updated_at: string | null
  user_count: number
}

export interface NotificationRule {
  id: number
  name: string
  description: string | null
  conditions: Record<string, unknown>
  event_type: string | null
  queue_key: string | null
  priority: string | null
  issue_type: string | null
  group_id: number | null
  group_name: string | null
  message_template: string | null
  is_active: boolean
  created_at: string
  updated_at: string | null
}

export interface TrackerRequest {
  id: number
  event_type: string | null
  issue_key: string | null
  issue_summary: string | null
  issue_description: string | null
  issue_type: string | null
  issue_priority: string | null
  issue_status: string | null
  queue_key: string | null
  queue_name: string | null
  author_login: string | null
  assignee_login: string | null
  raw_payload: Record<string, unknown> | null
  is_processed: boolean
  notifications_sent: number
  processing_error: string | null
  received_at: string
  processed_at: string | null
}

export interface TrackerRequestStats {
  total_requests: number
  processed_requests: number
  failed_requests: number
  total_notifications_sent: number
  requests_by_event_type: Record<string, number>
  requests_by_queue: Record<string, number>
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  per_page: number
}

export interface LoginRequest {
  username: string
  password: string
}

export interface Token {
  access_token: string
  token_type: string
}

export interface Admin {
  id: number
  username: string
  email: string | null
  is_active: boolean
  is_superadmin: boolean
}
