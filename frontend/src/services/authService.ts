/**
 * Secure token management service
 * Tokens are stored in sessionStorage (cleared on tab close)
 * Not exposed to window object to minimize XSS attack surface
 */

const TOKEN_KEY = 'twiggy_genie_token'
const USER_DATA_KEY = 'twiggy_genie_user'
const TOKEN_EXPIRY_KEY = 'twiggy_genie_token_expiry'

interface UserData {
  userId: string
  diet: string
  allergens: string[]
  city: string
  budget: number
  createdAt: string
}

interface AuthResponse {
  token: string
  userId?: string
}

class AuthService {
  /**
   * Store token securely in sessionStorage (cleared on tab close)
   * Never expose tokens on window object
   */
  static setToken(token: string, userData?: Partial<UserData>): void {
    if (!token) {
      console.warn('Attempted to store empty token')
      return
    }

    try {
      sessionStorage.setItem(TOKEN_KEY, token)
      
      // Store token expiry (1 hour from now)
      const expiryTime = Date.now() + 60 * 60 * 1000
      sessionStorage.setItem(TOKEN_EXPIRY_KEY, expiryTime.toString())

      if (userData) {
        const userWithTimestamp: UserData = {
          userId: userData.userId || '',
          diet: userData.diet || 'veg',
          allergens: userData.allergens || [],
          city: userData.city || '',
          budget: userData.budget || 0,
          createdAt: new Date().toISOString(),
        }
        sessionStorage.setItem(USER_DATA_KEY, JSON.stringify(userWithTimestamp))
      }
    } catch (error) {
      console.error('Failed to store token:', error)
      // Fail silently to avoid exposing storage details
    }
  }

  /**
   * Retrieve token from sessionStorage
   * Returns null if expired or missing
   */
  static getToken(): string | null {
    try {
      const token = sessionStorage.getItem(TOKEN_KEY)
      const expiry = sessionStorage.getItem(TOKEN_EXPIRY_KEY)

      if (!token || !expiry) {
        return null
      }

      // Check if token has expired
      if (Date.now() > parseInt(expiry, 10)) {
        this.clearToken()
        return null
      }

      return token
    } catch (error) {
      console.error('Failed to retrieve token:', error)
      return null
    }
  }

  /**
   * Get stored user data
   */
  static getUserData(): UserData | null {
    try {
      const data = sessionStorage.getItem(USER_DATA_KEY)
      return data ? JSON.parse(data) : null
    } catch (error) {
      console.error('Failed to retrieve user data:', error)
      return null
    }
  }

  /**
   * Check if user is authenticated
   */
  static isAuthenticated(): boolean {
    return this.getToken() !== null
  }

  /**
   * Check if token is expiring soon (within 5 minutes)
   */
  static isTokenExpiringSoon(): boolean {
    try {
      const expiry = sessionStorage.getItem(TOKEN_EXPIRY_KEY)
      if (!expiry) return false

      const expiryTime = parseInt(expiry, 10)
      const timeUntilExpiry = expiryTime - Date.now()
      
      // Warn if less than 5 minutes until expiry
      return timeUntilExpiry < 5 * 60 * 1000
    } catch {
      return false
    }
  }

  /**
   * Clear all auth data
   * Called on logout or token expiry
   */
  static clearToken(): void {
    try {
      sessionStorage.removeItem(TOKEN_KEY)
      sessionStorage.removeItem(USER_DATA_KEY)
      sessionStorage.removeItem(TOKEN_EXPIRY_KEY)
    } catch (error) {
      console.error('Failed to clear token:', error)
    }
  }

  /**
   * Refresh token by calling backend
   * (Implement server-side token refresh if needed)
   */
  static async refreshToken(apiUrl: string): Promise<string | null> {
    try {
      // This would call a refresh endpoint if implemented
      // For now, tokens must be recreated by calling /api/eval/token
      console.info('Token refresh not yet implemented - create new session')
      return null
    } catch (error) {
      console.error('Failed to refresh token:', error)
      return null
    }
  }

  /**
   * Create authorization header
   */
  static getAuthHeader(): Record<string, string> | null {
    const token = this.getToken()
    if (!token) return null

    return {
      Authorization: `Bearer ${token}`,
    }
  }
}

export default AuthService
export type { UserData, AuthResponse }
