/**
 * Secure API client with automatic token injection
 * Uses AuthService for token management
 */

import AuthService from './authService'

interface FetchOptions extends RequestInit {
  skipAuth?: boolean
}

interface ApiResponse<T = unknown> {
  ok: boolean
  status: number
  data?: T
  error?: string
}

class ApiClient {
  private baseUrl: string

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl
  }

  /**
   * Make authenticated API request
   * Automatically injects Bearer token from sessionStorage
   */
  private async request<T>(
    endpoint: string,
    options: FetchOptions = {}
  ): Promise<ApiResponse<T>> {
    const { skipAuth = false, ...fetchOptions } = options

    const url = `${this.baseUrl}${endpoint}`

    // Prepare headers
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...fetchOptions.headers,
    }

    // Add authorization header if not skipped
    if (!skipAuth) {
      const authHeader = AuthService.getAuthHeader()
      if (authHeader) {
        Object.assign(headers, authHeader)
      } else if (!endpoint.includes('/eval/token')) {
        // Don't require auth for token creation endpoint
        return {
          ok: false,
          status: 401,
          error: 'Not authenticated',
        }
      }
    }

    try {
      const response = await fetch(url, {
        ...fetchOptions,
        headers,
        credentials: 'include', // Include cookies for CSRF protection if used
      })

      const data = await response.json().catch(() => ({}))

      return {
        ok: response.ok,
        status: response.status,
        data: response.ok ? data : undefined,
        error: response.ok ? undefined : data.detail || data.error || 'Request failed',
      }
    } catch (error) {
      console.error(`API request failed: ${endpoint}`, error)
      return {
        ok: false,
        status: 0,
        error: 'Network error. Please check your connection.',
      }
    }
  }

  /**
   * GET request
   */
  async get<T>(endpoint: string, options?: FetchOptions): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...options, method: 'GET' })
  }

  /**
   * POST request
   */
  async post<T>(
    endpoint: string,
    body?: unknown,
    options?: FetchOptions
  ): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    })
  }

  /**
   * PUT request
   */
  async put<T>(
    endpoint: string,
    body?: unknown,
    options?: FetchOptions
  ): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'PUT',
      body: body ? JSON.stringify(body) : undefined,
    })
  }

  /**
   * DELETE request
   */
  async delete<T>(
    endpoint: string,
    body?: unknown,
    options?: FetchOptions
  ): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, {
      ...options,
      method: 'DELETE',
      body: body ? JSON.stringify(body) : undefined,
    })
  }

  /**
   * Create user session (token creation)
   */
  async createSession<T>(userProfile: {
    diet: string
    allergens: string[]
    city: string
    budget: number
  }): Promise<ApiResponse<T>> {
    return this.post<T>('/api/eval/token', userProfile, { skipAuth: true })
  }

  /**
   * Chat endpoint
   */
  async chat<T>(message: {
    message: string
    latitude?: number | null
    longitude?: number | null
  }): Promise<ApiResponse<T>> {
    return this.post<T>('/api/ai/chat', message)
  }

  /**
   * View cart
   */
  async viewCart<T>(): Promise<ApiResponse<T>> {
    return this.get<T>('/api/cart/view')
  }

  /**
   * Remove from cart
   */
  async removeFromCart<T>(dishId: string): Promise<ApiResponse<T>> {
    return this.delete<T>('/api/cart/remove', { dish_id: dishId })
  }

  /**
   * Preview order
   */
  async previewOrder<T>(): Promise<ApiResponse<T>> {
    return this.post<T>('/api/orders/preview')
  }

  /**
   * Place order
   */
  async placeOrder<T>(confirmationId: string): Promise<ApiResponse<T>> {
    return this.post<T>('/api/orders/place', { confirmation_id: confirmationId })
  }

  /**
   * Track order
   */
  async trackOrder<T>(orderId: string): Promise<ApiResponse<T>> {
    return this.get<T>(`/api/orders/track/${orderId}`)
  }
}

export default ApiClient
export type { FetchOptions, ApiResponse }
