import { useState, useEffect, useCallback } from 'react'
import { getMe, login as loginApi } from '../services/api'
import type { Admin } from '../types'

export function useAuth() {
  const [admin, setAdmin] = useState<Admin | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  const checkAuth = useCallback(async () => {
    const token = localStorage.getItem('token')
    if (!token) {
      setIsLoading(false)
      return
    }

    try {
      const adminData = await getMe()
      setAdmin(adminData)
    } catch {
      localStorage.removeItem('token')
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  const login = async (username: string, password: string) => {
    const { access_token } = await loginApi(username, password)
    localStorage.setItem('token', access_token)
    await checkAuth()
  }

  const logout = () => {
    localStorage.removeItem('token')
    setAdmin(null)
  }

  return {
    admin,
    isAuthenticated: !!admin,
    isLoading,
    login,
    logout,
  }
}
