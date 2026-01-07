import axios from 'axios'
import type {
  User,
  Group,
  NotificationRule,
  TrackerRequest,
  TrackerRequestStats,
  PaginatedResponse,
  Token,
  Admin,
} from '../types'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Auth
export const login = async (username: string, password: string): Promise<Token> => {
  const response = await api.post('/auth/login', { username, password })
  return response.data
}

export const getMe = async (): Promise<Admin> => {
  const response = await api.get('/auth/me')
  return response.data
}

// Users
export const getUsers = async (params?: {
  page?: number
  per_page?: number
  search?: string
  is_active?: boolean
}): Promise<PaginatedResponse<User>> => {
  const response = await api.get('/users', { params })
  return response.data
}

export const getUser = async (id: number): Promise<User> => {
  const response = await api.get(`/users/${id}`)
  return response.data
}

export const createUser = async (data: Partial<User>): Promise<User> => {
  const response = await api.post('/users', data)
  return response.data
}

export const updateUser = async (id: number, data: Partial<User>): Promise<User> => {
  const response = await api.put(`/users/${id}`, data)
  return response.data
}

export const deleteUser = async (id: number): Promise<void> => {
  await api.delete(`/users/${id}`)
}

export const addUserToGroup = async (userId: number, groupId: number): Promise<void> => {
  await api.post(`/users/${userId}/groups/${groupId}`)
}

export const removeUserFromGroup = async (userId: number, groupId: number): Promise<void> => {
  await api.delete(`/users/${userId}/groups/${groupId}`)
}

// Groups
export const getGroups = async (params?: {
  page?: number
  per_page?: number
  search?: string
  is_active?: boolean
}): Promise<PaginatedResponse<Group>> => {
  const response = await api.get('/groups', { params })
  return response.data
}

export const getGroup = async (id: number): Promise<Group> => {
  const response = await api.get(`/groups/${id}`)
  return response.data
}

export const createGroup = async (data: Partial<Group> & { user_ids?: number[] }): Promise<Group> => {
  const response = await api.post('/groups', data)
  return response.data
}

export const updateGroup = async (id: number, data: Partial<Group> & { user_ids?: number[] }): Promise<Group> => {
  const response = await api.put(`/groups/${id}`, data)
  return response.data
}

export const deleteGroup = async (id: number): Promise<void> => {
  await api.delete(`/groups/${id}`)
}

export const getGroupUsers = async (groupId: number): Promise<User[]> => {
  const response = await api.get(`/groups/${groupId}/users`)
  return response.data
}

// Notification Rules
export const getNotificationRules = async (params?: {
  page?: number
  per_page?: number
  is_active?: boolean
  group_id?: number
  event_type?: string
}): Promise<PaginatedResponse<NotificationRule>> => {
  const response = await api.get('/notification-rules', { params })
  return response.data
}

export const getNotificationRule = async (id: number): Promise<NotificationRule> => {
  const response = await api.get(`/notification-rules/${id}`)
  return response.data
}

export const createNotificationRule = async (data: Partial<NotificationRule>): Promise<NotificationRule> => {
  const response = await api.post('/notification-rules', data)
  return response.data
}

export const updateNotificationRule = async (
  id: number,
  data: Partial<NotificationRule>
): Promise<NotificationRule> => {
  const response = await api.put(`/notification-rules/${id}`, data)
  return response.data
}

export const deleteNotificationRule = async (id: number): Promise<void> => {
  await api.delete(`/notification-rules/${id}`)
}

// Tracker Requests
export const getTrackerRequests = async (params?: {
  page?: number
  per_page?: number
  event_type?: string
  queue_key?: string
  is_processed?: boolean
  issue_key?: string
}): Promise<PaginatedResponse<TrackerRequest>> => {
  const response = await api.get('/tracker-requests', { params })
  return response.data
}

export const getTrackerRequest = async (id: number): Promise<TrackerRequest> => {
  const response = await api.get(`/tracker-requests/${id}`)
  return response.data
}

export const getTrackerStats = async (): Promise<TrackerRequestStats> => {
  const response = await api.get('/tracker-requests/stats')
  return response.data
}

export const deleteTrackerRequest = async (id: number): Promise<void> => {
  await api.delete(`/tracker-requests/${id}`)
}

export const testWebhook = async (): Promise<{ status: string; request_id: number }> => {
  const response = await api.post('/webhook/test')
  return response.data
}

export default api
