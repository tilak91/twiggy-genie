import { useState, useEffect, useCallback } from 'react'
import AuthService, { type UserData } from '../services/authService'

interface UseAuthReturn {
  token: string | null
  userData: UserData | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
  login: (userData: Partial<UserData>) => Promise<string | null>
  logout: () => void
  refreshToken: () => Promise<void>
}

/**
 * Custom hook for managing authentication state
 * Uses secure sessionStorage for token storage
 */
export function useAuth(apiUrl: string): UseAuthReturn {
  const [token, setToken] = useState<string | null>(null)
  const [userData, setUserData] = useState<UserData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Initialize auth state from sessionStorage
  useEffect(() => {
    const storedToken = AuthService.getToken()
    const storedUserData = AuthService.getUserData()

    setToken(storedToken)
    setUserData(storedUserData)
    setIsLoading(false)
  }, [])

  // Check token expiry periodically (every minute)
  useEffect(() => {
    if (!token) return

    const interval = setInterval(() => {
      if (AuthService.isTokenExpiringSoon()) {
        console.warn('Token expiring soon')
        // Could trigger automatic refresh or warning here
      }
    }, 60000)

    return () => clearInterval(interval)
  }, [token])

  const login = useCallback(
    async (userProfile: Partial<UserData>): Promise<string | null> => {
      setIsLoading(true)
      setError(null)

      try {
        const response = await fetch(`${apiUrl}/api/eval/token`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            diet: userProfile.diet || 'veg',
            allergens: userProfile.allergens || [],
            city: userProfile.city || 'Hyderabad',
            budget: userProfile.budget || 500,
          }),
          credentials: 'include', // Send cookies if backend uses them
        })

        if (!response.ok) {
          throw new Error('Failed to create user session')
        }

        const data = await response.json()
        const newToken = data.token

        if (!newToken) {
          throw new Error('No token received from server')
        }

        // Store token and user data securely
        const userDataWithId: UserData = {
          userId: data.userId || '',
          diet: userProfile.diet || 'veg',
          allergens: userProfile.allergens || [],
          city: userProfile.city || '',
          budget: userProfile.budget || 0,
          createdAt: new Date().toISOString(),
        }

        AuthService.setToken(newToken, userDataWithId)
        setToken(newToken)
        setUserData(userDataWithId)
        setIsLoading(false)

        return newToken
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : 'Authentication failed'
        setError(errorMessage)
        setIsLoading(false)
        return null
      }
    },
    [apiUrl]
  )

  const logout = useCallback(() => {
    AuthService.clearToken()
    setToken(null)
    setUserData(null)
    setError(null)
  }, [])

  const refreshToken = useCallback(async () => {
    setIsLoading(true)
    try {
      const newToken = await AuthService.refreshToken(apiUrl)
      if (newToken) {
        setToken(newToken)
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : 'Token refresh failed'
      setError(errorMessage)
    } finally {
      setIsLoading(false)
    }
  }, [apiUrl])

  return {
    token,
    userData,
    isAuthenticated: token !== null,
    isLoading,
    error,
    login,
    logout,
    refreshToken,
  }
}
