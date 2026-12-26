import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import App, { cleanGenieReply } from '../../App'
import AuthService from '../../services/authService'

// Mock Leaflet-heavy map page so App interaction tests stay focused and fast
vi.mock('../../pages/RestaurantMapPage', () => ({
  RestaurantMapPage: ({ token }: { token: string }) => (
    <div data-testid="mock-map-page">Map Page (token={token ? 'present' : 'missing'})</div>
  ),
}))

describe('App interactive flows and cursor/disabled root cause', () => {
  const originalFetch = globalThis.fetch

  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
    AuthService.clearToken()
    vi.clearAllMocks()
    // jsdom lacks scrollIntoView
    Element.prototype.scrollIntoView = vi.fn()
  })

  afterEach(() => {
    globalThis.fetch = originalFetch
  })

  it('creates a session once, enables suggestion cards and composer, and sends chat message', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.endsWith('/api/eval/token')) {
        return new Response(JSON.stringify({ token: 'tok_test_123' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.endsWith('/api/cart/view')) {
        return new Response(JSON.stringify({ message: 'empty', restaurant_count: 0, cart: null }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.endsWith('/api/notifications')) {
        return new Response(JSON.stringify([
          {
            id: 'notif_1',
            type: 'order_placed',
            message: 'Order TG-TEST placed!',
            read: false,
            created_at: new Date().toISOString(),
          },
        ]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.endsWith('/api/notifications/read-all')) {
        return new Response(JSON.stringify({ status: 'success', updated_count: 1 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.endsWith('/api/ai/chat')) {
        const body = JSON.parse(String(init?.body || '{}'))
        return new Response(JSON.stringify({
          success: true,
          reply: `Verified match for: **${body.message}**`,
          user_city: 'Hyderabad',
          location_used: false,
        }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      return new Response(JSON.stringify({}), { status: 404 })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(<App />)

    // Wait for suggestion cards to become ENABLED (not permanently disabled/not-allowed)
    const spicyButton = await screen.findByRole('button', { name: /Something spicy/i })
    await waitFor(() => {
      expect(spicyButton.hasAttribute('disabled')).toBe(false)
    })

    const input = screen.getByPlaceholderText(/Tell Genie what you are craving/i) as HTMLInputElement
    expect(input.disabled).toBe(false)

    // Token endpoint should only be called once
    const tokenCalls = fetchMock.mock.calls.filter(([u]) => String(u).endsWith('/api/eval/token'))
    expect(tokenCalls.length).toBe(1)

    // Click suggestion card -> calls /api/ai/chat and renders reply
    fireEvent.click(spicyButton)
    await waitFor(() => {
      expect(screen.getByText(/Verified match for:/i)).toBeTruthy()
    })

    // Open notifications dropdown and mark all read
    const notifBtn = screen.getByRole('button', { name: /Notifications/i })
    fireEvent.click(notifBtn)
    await waitFor(() => {
      expect(screen.getByText('Order TG-TEST placed!')).toBeTruthy()
    })
    fireEvent.click(screen.getByRole('button', { name: /Mark all read/i }))
    await waitFor(() => {
      expect(fetchMock.mock.calls.some(([u]) => String(u).endsWith('/api/notifications/read-all'))).toBe(true)
    })
  })

  it('shows Retry button when session creation fails and recovers on click', async () => {
    let attempts = 0
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/api/eval/token')) {
        attempts += 1
        if (attempts === 1) {
          return new Response(JSON.stringify({ error: 'Rate limit exceeded' }), {
            status: 429,
            headers: { 'Content-Type': 'application/json' },
          })
        }
        return new Response(JSON.stringify({ token: 'tok_recovered' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.endsWith('/api/cart/view')) {
        return new Response(JSON.stringify({ cart: null }), { status: 200 })
      }
      if (url.endsWith('/api/notifications')) {
        return new Response(JSON.stringify([]), { status: 200 })
      }
      return new Response(JSON.stringify({}), { status: 404 })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(<App />)

    // Failure shows Retry button instead of silently locking the UI
    const retryBtn = await screen.findByRole('button', { name: /Retry/i })
    expect(retryBtn).toBeTruthy()
    const spicyButton = screen.getByRole('button', { name: /Something spicy/i })
    expect(spicyButton.hasAttribute('disabled')).toBe(true)

    // Clicking Retry recovers and enables interactive buttons
    fireEvent.click(retryBtn)
    await waitFor(() => {
      expect(spicyButton.hasAttribute('disabled')).toBe(false)
    })
  })

  it('supports cart quantity + / - and remove controls and Orders navigation', async () => {
    let qty = 2
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.endsWith('/api/eval/token')) {
        return new Response(JSON.stringify({ token: 'tok_cart_123' }), { status: 200 })
      }
      if (url.endsWith('/api/cart/view')) {
        return new Response(JSON.stringify({
          cart: qty > 0
            ? {
                restaurants: [
                  {
                    restaurant_id: 'R058',
                    restaurant_name: 'Dosa Darbar 58',
                    items: [{ dish_id: 'D1438', name: 'Idli Sambar', price: 200, quantity: qty }],
                    total: qty * 200,
                  },
                ],
                total: qty * 200,
              }
            : null,
        }), { status: 200 })
      }
      if (url.endsWith('/api/cart/add')) {
        const body = JSON.parse(String(init?.body || '{}'))
        qty += body.quantity || 1
        return new Response(JSON.stringify({ message: 'added', cart: {} }), { status: 200 })
      }
      if (url.endsWith('/api/cart/remove')) {
        const body = JSON.parse(String(init?.body || '{}'))
        qty = body.quantity ? Math.max(0, qty - body.quantity) : 0
        return new Response(JSON.stringify({ message: 'updated', cart: {} }), { status: 200 })
      }
      if (url.endsWith('/api/notifications')) {
        return new Response(JSON.stringify([]), { status: 200 })
      }
      if (url.includes('/api/orders/history')) {
        return new Response(JSON.stringify([]), { status: 200 })
      }
      return new Response(JSON.stringify({}), { status: 404 })
    })
    globalThis.fetch = fetchMock as unknown as typeof fetch

    render(<App />)

    // Wait for cart to load
    await waitFor(() => {
      expect(screen.getByText('2')).toBeTruthy()
    })

    // Open cart drawer
    fireEvent.click(screen.getByRole('button', { name: /Open cart/i }))
    await waitFor(() => {
      expect(screen.getByText('Idli Sambar')).toBeTruthy()
    })

    // Increase qty
    fireEvent.click(screen.getByRole('button', { name: /Increase quantity of Idli Sambar/i }))
    await waitFor(() => {
      // Item subtotal, restaurant subtotal, and combined total all update to ₹600.00
      expect(screen.getAllByText('₹600.00').length).toBe(3)
    })

    // Decrease qty
    fireEvent.click(screen.getByRole('button', { name: /Decrease quantity of Idli Sambar/i }))
    await waitFor(() => {
      expect(qty).toBe(2)
    })

    // Remove item completely
    fireEvent.click(screen.getByRole('button', { name: /^Remove Idli Sambar$/i }))
    await waitFor(() => {
      expect(screen.getByText(/Your cart is empty/i)).toBeTruthy()
    })

    // Close cart drawer and switch to Orders view
    fireEvent.click(screen.getByRole('button', { name: /Close cart/i }))
    fireEvent.click(screen.getByRole('button', { name: /^Orders$/i }))
    await waitFor(() => {
      expect(screen.getByText(/No Orders Yet/i)).toBeTruthy()
    })

    // Switch to Map view
    fireEvent.click(screen.getByRole('button', { name: /^Map$/i }))
    await waitFor(() => {
      expect(screen.getByTestId('mock-map-page')).toBeTruthy()
    })
  })

  it('cleans internal flags and leftover asterisk/bold markdown cleanly', () => {
    const raw = [
      'Here are restaurants near you:',
      '',
      '*“Ordering available” means the restaurant is flagged as **has_local_menu=true** and **is_orderable=true**, so you can view its menu and place an order through Twiggy.*',
      '',
      'If you’d like to see the full menu, let me know!',
    ].join('\n')

    const cleaned = cleanGenieReply(raw)
    expect(cleaned).not.toContain('****')
    expect(cleaned).not.toContain('has_local_menu')
    expect(cleaned).not.toContain('is_orderable')
    expect(cleaned).not.toMatch(/^\*/m)
    expect(cleaned).toContain('Here are restaurants near you:')
    expect(cleaned).toContain('If you’d like to see the full menu, let me know!')

    const inlineRaw = 'Verified (**has_local_menu=true**, `is_orderable=true`) — ready to order!'
    const inlineCleaned = cleanGenieReply(inlineRaw)
    expect(inlineCleaned).not.toContain('*')
    expect(inlineCleaned).not.toContain('`')
    expect(inlineCleaned).not.toContain('has_local_menu')
  })
})
