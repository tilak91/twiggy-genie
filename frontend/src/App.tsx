
import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Sparkles,
  Search,
  Mic,
  MicOff,
  ShoppingBag,
  MapPin,
  Send,
  Bot,
  User,
  AlertCircle,
  Volume2,
  VolumeX,
  X,
  Trash2,
  RefreshCw,
  Store,
  Utensils,
  ArrowUpRight,
  Navigation,
  Map,
  MessageSquare,
  Bell,
  Clock,
  Plus,
  Minus,
} from 'lucide-react'
import { RestaurantMapPage } from './pages/RestaurantMapPage'
import { OrderHistory } from './pages/OrderHistory'
import AuthService from './services/authService'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

type ChatMessage = {
  text: string
  sender: 'user' | 'genie'
}

type CartItem = {
  dish_id: string
  name: string
  price: number
  quantity: number
  subtotal?: number
}

type RestaurantCart = {
  restaurant_id: string
  restaurant_name?: string
  items: CartItem[]
  total?: number
}

type CartData = {
  restaurants: RestaurantCart[]
  total: number
}

type UserLocation = {
  latitude: number
  longitude: number
}

type NotificationItem = {
  id: string
  type: string
  message: string
  read: boolean
  created_at: string
}

interface SpeechRecognitionAlternativeLike {
  transcript: string
}

interface SpeechRecognitionResultLike {
  isFinal: boolean
  [index: number]: SpeechRecognitionAlternativeLike
}

interface SpeechRecognitionEventLike extends Event {
  resultIndex: number
  results: ArrayLike<SpeechRecognitionResultLike>
}

interface SpeechRecognitionLike {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: ((event: Event) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

declare global {
  interface Window {
    SpeechRecognition?: new () => SpeechRecognitionLike
    webkitSpeechRecognition?: new () => SpeechRecognitionLike
  }
}

// Hide implementation metadata if it appears in AI-generated text and clean up
// any empty markdown wrappers (****, ** **, `` ``, orphan *) left behind.
// Do not hide real availability or menu explanations.
export function cleanGenieReply(text: string) {
  return text
    .split('\n')
    .filter((line) => {
      const internalField =
        /^\s*[-*•]?\s*(has_local_menu|is_orderable|dataset_match|restaurant_id|dish_id|opening_status|location_source|distance_type)\s*[:=]/i

      // Drop explanatory footnote lines that only reference internal boolean flags
      const flagFootnote =
        /^\s*\*?\s*[“"']?ordering\s+available[”"']?\s+means\b.*\b(has_local_menu|is_orderable|dataset_match)\b/i

      return !internalField.test(line) && !flagFootnote.test(line)
    })
    .join('\n')
    // Strip internal flag key=value tokens INCLUDING any surrounding markdown emphasis or backticks
    .replace(
      /(\*\*|__|`|\*|_)?\b(has_local_menu|is_orderable|dataset_match)\s*[:=]\s*(true|false)\b(\*\*|__|`|\*|_)?/gi,
      ''
    )
    // Remove leftover empty markdown wrappers (e.g., ****, ** **, ``, __ __)
    .replace(/\*{4,}/g, '')
    .replace(/\*\*\s*\*\*/g, '')
    .replace(/__\s*__/g, '')
    .replace(/`\s*`/g, '')
    // Replace broken "flagged as  and ," phrasing if a line still survived
    .replace(/\bflagged\s+as\s+(and|,|\s)*,?\s*(?=so\b|you\b|\.)/gi, 'available for ordering, ')
    // Clean dangling unmatched single asterisk directly before an opening quote or sentence
    .replace(/^\s*\*(?!\*)\s*(?=[“"'])/gm, '')
    .replace(/([.!?,])\s*\*(?!\*)\s*$/gm, '$1')
    // Remove orphan bullet/space/empty-parens artifacts
    .replace(/\(\s*[,;:\s-]*\)/g, '')
    .replace(/[ \t]+\n/g, '\n')
    .replace(/[ \t]{2,}/g, ' ')
    .replace(/\s+([,.;:!?])/g, '$1')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

function App() {
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [token, setToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [view, setView] = useState<'chat' | 'map' | 'orders'>('chat')
  const [sessionLoading, setSessionLoading] = useState(false)

  const [isListening, setIsListening] = useState(false)
  const [voiceEnabled, setVoiceEnabled] = useState(true)
  const [voiceSupported, setVoiceSupported] = useState(true)
  const [voiceMode, setVoiceMode] = useState(false)

  const [cartOpen, setCartOpen] = useState(false)
  const [cart, setCart] = useState<CartData | null>(null)
  const [cartLoading, setCartLoading] = useState(false)
  const [cartError, setCartError] = useState('')

  const [notifOpen, setNotifOpen] = useState(false)
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [notifLoading, setNotifLoading] = useState(false)

  const [userLocation, setUserLocation] = useState<UserLocation | null>(null)
  const [locationLoading, setLocationLoading] = useState(false)
  const [locationError, setLocationError] = useState('')

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const isListeningRef = useRef(false)
  const loadingRef = useRef(false)
  const voiceModeRef = useRef(false)
  const sessionInitRef = useRef(false)

  // Create or reuse user session (prevents React StrictMode double-POST hitting 10/min rate limit)
  const createUserSession = async (forceNew = false) => {
    if (!forceNew) {
      const existing = AuthService.getToken()
      if (existing) {
        setToken(existing)
        setError('')
        return
      }
    }

    setSessionLoading(true)
    setError('')

    try {
      const response = await fetch(`${API_URL}/api/eval/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          diet: 'veg',
          allergens: [],
          city: 'Hyderabad',
          budget: 500,
        }),
      })

      const data = await response.json().catch(() => ({}))
      if (!response.ok || !data.token) {
        throw new Error(data.detail || data.error || 'Could not create user session')
      }

      AuthService.setToken(data.token, {
        diet: 'veg',
        allergens: [],
        city: 'Hyderabad',
        budget: 500,
      })
      setToken(data.token)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Backend connection failed')
    } finally {
      setSessionLoading(false)
    }
  }

  useEffect(() => {
    if (sessionInitRef.current) return
    sessionInitRef.current = true
    void createUserSession()
  }, [])

  // Request browser GPS
  const requestLocation = () => {
    if (!navigator.geolocation) {
      setLocationError('Geolocation is not supported by this browser.')
      return
    }

    setLocationLoading(true)
    setLocationError('')
    setError('')

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setUserLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        })
        setLocationLoading(false)
        setLocationError('')
      },
      (geoError) => {
        let errorMessage = 'Could not retrieve your location.'

        if (geoError.code === geoError.PERMISSION_DENIED) {
          errorMessage = 'Location permission denied. Allow location access in browser settings.'
        } else if (geoError.code === geoError.POSITION_UNAVAILABLE) {
          errorMessage = 'Your current location is unavailable.'
        } else if (geoError.code === geoError.TIMEOUT) {
          errorMessage = 'Location request timed out. Please try again.'
        }

        setLocationError(errorMessage)
        setLocationLoading(false)
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 60000,
      }
    )
  }

  // Speech recognition support
  useEffect(() => {
    const SpeechRecognitionAPI =
      window.SpeechRecognition || window.webkitSpeechRecognition

    setVoiceSupported(!!SpeechRecognitionAPI)

    return () => {
      voiceModeRef.current = false
      recognitionRef.current?.stop()
      window.speechSynthesis?.cancel()
    }
  }, [])

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  // Fetch cart
  const fetchCart = async () => {
    if (!token) return

    setCartLoading(true)
    setCartError('')

    try {
      const response = await fetch(`${API_URL}/api/cart/view`, {
        headers: { Authorization: `Bearer ${token}` },
      })

      const data = await response.json()

      if (response.status === 401) {
        AuthService.clearToken()
        setToken('')
        void createUserSession(true)
        return
      }

      if (!response.ok) {
        throw new Error(data.detail || 'Could not retrieve cart')
      }

      setCart(data.cart || null)
    } catch (err) {
      setCartError(err instanceof Error ? err.message : 'Unable to load cart')
    } finally {
      setCartLoading(false)
    }
  }

  // Fetch notifications
  const fetchNotifications = async () => {
    if (!token) return
    setNotifLoading(true)
    try {
      const response = await fetch(`${API_URL}/api/notifications`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (response.ok) {
        const data = await response.json()
        setNotifications(Array.isArray(data) ? data : [])
      }
    } catch {
      // Non-critical background fetch
    } finally {
      setNotifLoading(false)
    }
  }

  const markAllNotificationsRead = async () => {
    if (!token) return
    try {
      const response = await fetch(`${API_URL}/api/notifications/read-all`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      })
      if (response.ok) {
        setNotifications((prev) => prev.map((n) => ({ ...n, read: true })))
      }
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    if (token) {
      void fetchCart()
      void fetchNotifications()
    }
  }, [token])

  // Increase or decrease cart item quantity
  const updateCartItemQuantity = async (dishId: string, delta: number) => {
    if (!token) return
    setCartError('')

    try {
      if (delta > 0) {
        const response = await fetch(`${API_URL}/api/cart/add`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ dish_id: dishId, quantity: delta }),
        })
        const data = await response.json().catch(() => ({}))
        if (!response.ok) {
          throw new Error(data.detail || 'Could not update item quantity')
        }
      } else if (delta < 0) {
        const response = await fetch(`${API_URL}/api/cart/remove`, {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ dish_id: dishId, quantity: Math.abs(delta) }),
        })
        const data = await response.json().catch(() => ({}))
        if (!response.ok) {
          throw new Error(data.detail || 'Could not update item quantity')
        }
      }
      await fetchCart()
    } catch (err) {
      setCartError(err instanceof Error ? err.message : 'Unable to update item quantity')
    }
  }

  // Remove cart item completely
  const removeCartItem = async (dishId: string) => {
    if (!token) return

    setCartError('')

    try {
      const response = await fetch(`${API_URL}/api/cart/remove`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ dish_id: dishId }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Could not remove item')
      }

      await fetchCart()
    } catch (err) {
      setCartError(err instanceof Error ? err.message : 'Unable to remove item')
    }
  }

  // Restart microphone
  const resumeListening = () => {
    if (!voiceModeRef.current) return

    window.setTimeout(() => {
      if (
        voiceModeRef.current &&
        !isListeningRef.current &&
        !loadingRef.current
      ) {
        startVoiceInput()
      }
    }, 700)
  }

  // Start voice input
  const startVoiceInput = () => {
    const SpeechRecognitionAPI =
      window.SpeechRecognition || window.webkitSpeechRecognition

    if (!SpeechRecognitionAPI) {
      setError('Voice input is not supported in this browser.')
      return
    }

    if (
      !voiceModeRef.current ||
      isListeningRef.current ||
      loadingRef.current
    ) return

    const recognition = new SpeechRecognitionAPI()
    let recognizedText = ''
    let speechError = ''

    recognition.lang = 'en-IN'
    recognition.continuous = false
    recognition.interimResults = true

    recognition.onresult = (event) => {
      recognizedText = ''

      for (let i = 0; i < event.results.length; i++) {
        recognizedText += event.results[i][0].transcript + ' '
      }

      setMessage(recognizedText.trim())
    }

    recognition.onerror = (event) => {
      const errorEvent = event as Event & { error?: string }
      speechError = errorEvent.error || 'Unknown error'

      if (speechError !== 'no-speech') {
        setError(`Voice input error: ${speechError}`)
      }
    }

    recognition.onend = () => {
      isListeningRef.current = false
      setIsListening(false)

      if (!voiceModeRef.current) return

      if (recognizedText.trim() && !speechError) {
        setMessage('')
        void sendMessage(recognizedText.trim(), true)
      } else {
        resumeListening()
      }
    }

    recognitionRef.current = recognition

    try {
      recognition.start()
      isListeningRef.current = true
      setIsListening(true)
      setError('')
    } catch {
      isListeningRef.current = false
      setIsListening(false)
      setError('Microphone could not start. Please try again.')
      resumeListening()
    }
  }

  // Speak Genie response
  const speakReply = (text: string) => {
    if (!voiceEnabled || !('speechSynthesis' in window)) {
      resumeListening()
      return
    }

    window.speechSynthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'en-IN'
    utterance.rate = 1
    utterance.pitch = 1

    const voices = window.speechSynthesis.getVoices()
    const preferredVoice = voices.find(
      (voice) =>
        /female|zira|samantha|heera|priya/i.test(voice.name) &&
        /en/i.test(voice.lang)
    )

    if (preferredVoice) utterance.voice = preferredVoice

    utterance.onend = () => resumeListening()
    utterance.onerror = () => resumeListening()

    window.speechSynthesis.speak(utterance)
  }

  // Send chat message
  const sendMessage = async (voiceText?: string, fromVoice = false) => {
    const text = (voiceText ?? message).trim()

    if (!text || loadingRef.current || !token) return

    loadingRef.current = true
    setLoading(true)

    setMessages((previous) => [...previous, { text, sender: 'user' }])
    setMessage('')
    setError('')

    try {
      const response = await fetch(`${API_URL}/api/ai/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: text,
          latitude: userLocation?.latitude ?? null,
          longitude: userLocation?.longitude ?? null,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Genie could not process your request')
      }

      const reply = cleanGenieReply(
        data.reply || 'Sorry, I could not understand that request.'
      )

      setMessages((previous) => [
        ...previous,
        { text: reply, sender: 'genie' },
      ])

      void fetchCart()

      if (fromVoice && voiceModeRef.current) {
        speakReply(reply)
      } else if (voiceEnabled) {
        speakReply(reply)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      loadingRef.current = false
      setLoading(false)

      if (fromVoice && voiceModeRef.current) resumeListening()
    }
  }

  // Toggle hands-free mode
  const toggleListening = () => {
    if (voiceModeRef.current) {
      voiceModeRef.current = false
      setVoiceMode(false)
      recognitionRef.current?.stop()
      isListeningRef.current = false
      setIsListening(false)
      window.speechSynthesis?.cancel()
      setMessage('')
      setError('')
      return
    }

    voiceModeRef.current = true
    setVoiceMode(true)
    setMessage('')
    setError('')
    startVoiceInput()
  }

  const isChatStarted = messages.length > 0

  const totalItems =
    cart?.restaurants.reduce(
      (total, restaurant) =>
        total + restaurant.items.reduce((sum, item) => sum + item.quantity, 0),
      0
    ) ?? 0

  const formatPrice = (price: number) =>
    `₹${Number(price || 0).toFixed(2)}`

  const suggestions = [
    { label: 'Find food near me', icon: MapPin, prompt: 'Find restaurants near my location' },
    { label: 'Something spicy', icon: Sparkles, prompt: 'Find something spicy to eat' },
    { label: 'Vegetarian food', icon: Utensils, prompt: 'Show me vegetarian dishes' },
    { label: 'Explore South Indian', icon: Store, prompt: 'Find South Indian food' },
  ]

  return (
    <main className="h-full flex flex-col overflow-hidden bg-[#09090b] text-white selection:bg-orange-500/30">

      {/* Background decoration - premium gradient orbs */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-40 -top-40 h-96 w-96 rounded-full bg-orange-600/[0.07] blur-[120px] animate-pulse" />
        <div className="absolute -right-40 top-1/3 h-96 w-96 rounded-full bg-amber-500/[0.05] blur-[120px] animate-pulse-soft" />
        <div className="absolute -bottom-40 left-1/3 h-80 w-80 rounded-full bg-orange-500/[0.03] blur-[100px]" />
      </div>

      {/* Navigation */}
      <nav className="sticky top-0 z-20 border-b border-white/[0.07] bg-gradient-to-b from-[#09090b]/95 via-[#09090b]/90 to-transparent backdrop-blur-2xl">
        <div className="app-header">
          <div className="mx-auto flex w-full items-center justify-between container-wide px-safe">
            {/* Logo */}
            <div className="flex items-center gap-4">
              <div className="logo-icon bg-gradient-to-br from-orange-400 to-orange-600 shadow-lg shadow-orange-600/20">
                <Sparkles size={24} className="text-white" />
              </div>
              <div className="logo-text">
                <h1>
                  Twiggy <span className="bg-gradient-to-r from-orange-400 to-orange-500 bg-clip-text text-transparent">Genie</span>
                </h1>
                <p className="logo-tagline">YOUR AI FOOD COMPANION</p>
              </div>
            </div>

            {/* Navigation Buttons */}
            <div className="nav-button-group">
              <button
                type="button"
                onClick={() => setView('chat')}
                className={`nav-button hidden sm:flex ${
                  view === 'chat'
                    ? 'border-orange-500/30 bg-orange-500/10 text-orange-400'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:border-orange-500/40 hover:bg-orange-500/5 hover:text-orange-400'
                }`}
              >
                <MessageSquare size={16} />
                Chat
              </button>

              <button
                type="button"
                onClick={() => setView('map')}
                className={`nav-button hidden sm:flex ${
                  view === 'map'
                    ? 'border-orange-500/30 bg-orange-500/10 text-orange-400'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:border-orange-500/40 hover:bg-orange-500/5 hover:text-orange-400'
                }`}
              >
                <Map size={16} />
                Map
              </button>

              <button
                type="button"
                onClick={() => setView('orders')}
                className={`nav-button hidden sm:flex ${
                  view === 'orders'
                    ? 'border-orange-500/30 bg-orange-500/10 text-orange-400'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:border-orange-500/40 hover:bg-orange-500/5 hover:text-orange-400'
                }`}
              >
                <Clock size={16} />
                Orders
              </button>

              <button
                type="button"
                onClick={requestLocation}
                disabled={locationLoading}
                className={`nav-button ${
                  userLocation
                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:border-orange-500/40 hover:bg-orange-500/5 hover:text-orange-400'
                }`}
              >
                <MapPin size={16} />
                <span className="hidden sm:inline">
                  {locationLoading ? 'Locating...' : userLocation ? 'GPS on' : 'Location'}
                </span>
              </button>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => {
                    const next = !notifOpen
                    setNotifOpen(next)
                    if (next) void fetchNotifications()
                  }}
                  aria-label="Notifications"
                  className="btn-icon relative border border-white/10 bg-white/[0.03] text-zinc-300 transition hover:border-orange-500/40 hover:bg-orange-500/10 hover:text-orange-400"
                >
                  <Bell size={18} />
                  {notifications.some((n) => !n.read) && (
                    <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-orange-500 text-[9px] font-bold text-white">
                      {notifications.filter((n) => !n.read).length}
                    </span>
                  )}
                </button>

                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 max-h-96 overflow-y-auto rounded-2xl border border-white/10 bg-[#141418] p-3 shadow-2xl z-50">
                    <div className="flex items-center justify-between pb-2 mb-2 border-b border-white/[0.07]">
                      <span className="text-sm font-semibold text-white">Notifications</span>
                      {notifications.some((n) => !n.read) && (
                        <button
                          type="button"
                          onClick={() => void markAllNotificationsRead()}
                          className="text-xs text-orange-400 hover:text-orange-300 p-0"
                        >
                          Mark all read
                        </button>
                      )}
                    </div>
                    {notifLoading ? (
                      <p className="text-xs text-zinc-400 py-4 text-center">Loading...</p>
                    ) : notifications.length === 0 ? (
                      <p className="text-xs text-zinc-500 py-4 text-center">No notifications yet</p>
                    ) : (
                      <div className="space-y-2">
                        {notifications.map((notif) => (
                          <div
                            key={notif.id}
                            className={`rounded-xl p-2.5 text-xs border ${
                              notif.read
                                ? 'border-white/[0.05] bg-white/[0.02] text-zinc-400'
                                : 'border-orange-500/20 bg-orange-500/[0.07] text-zinc-200'
                            }`}
                          >
                            <p>{notif.message}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <button
                type="button"
                onClick={() => {
                  setCartOpen(true)
                  void fetchCart()
                }}
                aria-label="Open cart"
                className="btn-icon relative border border-white/10 bg-white/[0.03] text-zinc-300 transition hover:border-orange-500/40 hover:bg-orange-500/10 hover:text-orange-400"
              >
                <ShoppingBag size={20} />
                {totalItems > 0 && (
                  <span className="absolute -right-2 -top-2 flex h-5 w-5 items-center justify-center rounded-full bg-gradient-to-r from-orange-500 to-orange-600 px-1 text-[10px] font-bold text-white shadow-lg shadow-orange-600/30">
                    {totalItems}
                  </span>
                )}
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Status messages */}
      <div className="relative z-10 mx-auto max-w-5xl px-4">
        {locationError && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mt-3 flex items-center gap-2 rounded-xl border border-amber-500/20 bg-amber-500/[0.06] p-3 text-xs text-amber-300 animate-in"
          >
            <AlertCircle size={15} />
            {locationError}
          </motion.div>
        )}

        {userLocation && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-3 flex items-center gap-2 text-[11px] text-emerald-400/80 animate-in"
          >
            <Navigation size={12} />
            Your GPS location is active.
          </motion.div>
        )}
      </div>

      {/* Cart drawer */}
      <AnimatePresence>
        {cartOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setCartOpen(false)}
              className="fixed inset-0 z-30 bg-black/70 backdrop-blur-sm"
            />

            <motion.aside
              initial={{ x: '100%' }}
              animate={{ x: 0 }}
              exit={{ x: '100%' }}
              transition={{ type: 'spring', damping: 28, stiffness: 260 }}
              className="fixed right-0 top-0 z-40 flex h-full w-full max-w-md flex-col border-l border-white/10 bg-gradient-to-b from-[#111114] to-[#09090b] shadow-2xl"
            >
              <div className="flex items-center justify-between border-b border-white/[0.07] px-safe py-6">
                <div>
                  <h2 className="text-3xl font-bold">Your cart</h2>
                  <p className="mt-2 text-sm text-zinc-500">
                    {totalItems} items · {cart?.restaurants.length ?? 0} restaurants
                  </p>
                </div>

                <button
                  onClick={() => setCartOpen(false)}
                  aria-label="Close cart"
                  className="btn-icon-lg ml-4"
                >
                  <X size={24} />
                </button>
              </div>

              <div className="flex-1 overflow-y-auto px-safe py-6">
                <button
                  onClick={() => void fetchCart()}
                  disabled={cartLoading}
                  className="mb-6 flex items-center gap-2 text-sm font-medium text-orange-400 hover:text-orange-300 disabled:opacity-50"
                >
                  <RefreshCw size={16} className={cartLoading ? 'animate-spin' : ''} />
                  Refresh cart
                </button>

                {cartError && (
                  <div className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-base text-red-300">
                    {cartError}
                  </div>
                )}

                {cartLoading && !cart && (
                  <p className="py-10 text-center text-sm text-zinc-400">
                    Loading your cart...
                  </p>
                )}

                {!cartLoading && (!cart || !cart.restaurants?.length) && (
                  <div className="flex flex-col items-center justify-center py-20 text-center">
                    <div className="mb-5 flex h-20 w-20 items-center justify-center rounded-2xl bg-orange-500/10 text-orange-400">
                      <ShoppingBag size={36} />
                    </div>
                    <h3 className="text-lg font-semibold">Your cart is empty</h3>
                    <p className="mt-3 max-w-xs text-base leading-6 text-zinc-500">
                      Find something delicious and ask Genie to add it to your cart.
                    </p>
                  </div>
                )}

                {cart?.restaurants?.map((restaurant) => {
                  const restaurantTotal =
                    restaurant.total ??
                    restaurant.items.reduce(
                      (sum, item) => sum + item.price * item.quantity,
                      0
                    )

                  return (
                    <div
                      key={restaurant.restaurant_id}
                      className="mb-4 overflow-hidden rounded-2xl border border-white/[0.08] bg-white/[0.025]"
                    >
                      <div className="flex items-center gap-4 border-b border-white/[0.07] p-4">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-orange-500/10 text-orange-400">
                          <Store size={20} />
                        </div>

                        <div className="min-w-0 flex-1">
                          <h3 className="truncate text-base font-semibold">
                            {restaurant.restaurant_name || restaurant.restaurant_id}
                          </h3>
                          <p className="mt-1 text-sm text-zinc-500">
                            {restaurant.items.length} dishes
                          </p>
                        </div>

                        <span className="text-base font-bold text-orange-400">
                          {formatPrice(restaurantTotal)}
                        </span>
                      </div>

                      <div className="divide-y divide-white/[0.05] px-4">
                        {restaurant.items.map((item) => (
                          <div key={item.dish_id} className="flex items-center gap-3 py-4">
                            <div className="min-w-0 flex-1">
                              <p className="truncate text-base font-medium text-zinc-200">
                                {item.name}
                              </p>
                              <p className="mt-1 text-sm text-zinc-500">
                                {formatPrice(item.price)} × {item.quantity}
                              </p>
                            </div>

                            <div className="flex items-center gap-1 rounded-lg border border-white/10 bg-white/[0.03] p-0.5">
                              <button
                                type="button"
                                onClick={() => void updateCartItemQuantity(item.dish_id, -1)}
                                aria-label={`Decrease quantity of ${item.name}`}
                                className="flex h-7 w-7 items-center justify-center rounded p-0 text-zinc-300 hover:bg-white/10"
                              >
                                <Minus size={14} />
                              </button>
                              <span className="w-6 text-center text-sm font-semibold">{item.quantity}</span>
                              <button
                                type="button"
                                onClick={() => void updateCartItemQuantity(item.dish_id, 1)}
                                aria-label={`Increase quantity of ${item.name}`}
                                className="flex h-7 w-7 items-center justify-center rounded p-0 text-zinc-300 hover:bg-white/10"
                              >
                                <Plus size={14} />
                              </button>
                            </div>

                            <p className="text-sm font-semibold min-w-[68px] text-right">
                              {formatPrice(item.subtotal ?? item.price * item.quantity)}
                            </p>

                            <button
                              type="button"
                              onClick={() => void removeCartItem(item.dish_id)}
                              title="Remove item"
                              aria-label={`Remove ${item.name}`}
                              className="p-2 text-zinc-500 transition hover:bg-red-500/10 hover:text-red-400"
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>

              {cart?.restaurants?.length ? (
                <div className="border-t border-white/[0.07] bg-[#151518] px-safe py-6">
                  <div className="mb-4 flex items-center justify-between">
                    <span className="text-base text-zinc-400">Combined total</span>
                    <span className="text-3xl font-extrabold text-orange-400">
                      {formatPrice(cart.total)}
                    </span>
                  </div>

                  <p className="mb-6 text-sm leading-6 text-zinc-500">
                    Your cart will be split into separate restaurant orders at checkout.
                  </p>

                  <button
                    type="button"
                    onClick={() => {
                      setCartOpen(false)
                      setView('chat')
                      void sendMessage('Please preview my cart and proceed to checkout.')
                    }}
                    className="btn-primary w-full flex items-center justify-center gap-2 bg-orange-500 hover:bg-orange-600 text-white"
                  >
                    Continue to checkout
                    <ArrowUpRight size={18} />
                  </button>
                </div>
              ) : null}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main interface */}
      {view === 'chat' ? (
        <section className="relative z-10 chat-container">
          <div className="mx-auto w-full container-wide px-safe flex flex-col h-full">
            {/* Welcome screen */}
            {!isChatStarted && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 20 }}
                className="welcome-container"
              >
              <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ delay: 0.1 }}
                className="welcome-badge border border-orange-500/20 bg-orange-500/[0.07] text-orange-300"
              >
                <Sparkles size={16} className="inline mr-2" />
                Meet your personal AI food companion
              </motion.div>

              <motion.h2
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.15 }}
                className="welcome-heading"
              >
                Your cravings,
                <br />
                <span className="bg-gradient-to-r from-orange-400 via-amber-300 to-orange-300 bg-clip-text text-transparent">
                  Genie&apos;s command.
                </span>
              </motion.h2>

              <motion.p
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="welcome-subheading"
              >
                Discover restaurants, explore menus and find your next favourite meal.
                Tell Genie what you&apos;re craving.
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.25 }}
                className="suggestions-grid"
              >
                {suggestions.map(({ label, icon: Icon, prompt }, index) => {
                  const isDisabled = !token || loading
                  return (
                    <motion.button
                      key={label}
                      type="button"
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      whileHover={!isDisabled ? { scale: 1.02, y: -2 } : {}}
                      whileTap={!isDisabled ? { scale: 0.98 } : {}}
                      transition={{ delay: 0.3 + index * 0.08 }}
                      onClick={() => void sendMessage(prompt)}
                      disabled={isDisabled}
                      className="suggestion-card"
                    >
                      <div className="suggestion-icon">
                        <Icon size={22} />
                      </div>
                      <span className="suggestion-text">{label}</span>
                      <ArrowUpRight size={18} className="text-zinc-600 group-hover:text-orange-400" />
                    </motion.button>
                  )
                })}
              </motion.div>

              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.5 }}
                className="mt-8 flex items-center gap-2 text-[11px] text-zinc-600"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                AI-powered food discovery
                <span className="mx-1 text-zinc-700">·</span>
                Voice enabled
                <span className="mx-1 text-zinc-700">·</span>
                Smart cart
              </motion.div>
            </motion.div>
            )}

            {/* Chat messages */}
            {isChatStarted && (
              <div className="messages-area">
                {messages.map((item, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`message-bubble ${item.sender === 'user' ? 'user' : 'genie'}`}
                  >
                    <div className={`message-avatar ${item.sender === 'user' ? 'bg-gradient-to-br from-orange-400 to-orange-600 text-white' : 'border border-orange-500/20 bg-orange-500/10 text-orange-400'}`}>
                      {item.sender === 'user' ? <User size={18} /> : <Bot size={20} />}
                    </div>

                    <div className="message-content">
                      <div className={`message-text`}>
                        {item.sender === 'user' ? (
                          <p className="whitespace-pre-wrap">{item.text}</p>
                        ) : (
                          <div className="prose prose-invert prose-sm max-w-none break-words
                            prose-p:my-2 prose-p:leading-7 prose-p:text-zinc-300
                            prose-headings:mb-3 prose-headings:mt-5 prose-headings:font-semibold prose-headings:text-white
                            prose-strong:text-white
                            prose-li:my-1 prose-li:leading-6 prose-li:text-zinc-300
                            prose-ul:my-3 prose-ol:my-3
                            prose-a:text-orange-400
                            prose-hr:border-white/10
                            prose-blockquote:border-orange-500 prose-blockquote:text-zinc-400
                            prose-code:rounded prose-code:bg-black/30 prose-code:px-1 prose-code:py-0.5 prose-code:text-orange-300
                            prose-pre:overflow-x-auto prose-pre:rounded-xl prose-pre:bg-black/40
                            [&_table]:block [&_table]:w-full [&_table]:overflow-x-auto [&_table]:text-left
                            [&_th]:border-b [&_th]:border-white/10 [&_th]:px-3 [&_th]:py-2 [&_th]:text-xs [&_th]:text-orange-400
                            [&_td]:border-b [&_td]:border-white/[0.05] [&_td]:px-3 [&_td]:py-2 [&_td]:text-xs
                            [&_tr:last-child_td]:border-0"
                          >
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                              {item.text}
                            </ReactMarkdown>
                          </div>
                        )}
                      </div>
                    </div>
                  </motion.div>
                ))}

                {loading && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="message-bubble genie"
                  >
                    <div className="message-avatar border border-orange-500/20 bg-orange-500/10 text-orange-400">
                      <Bot size={20} />
                    </div>
                    <div className="message-content">
                      <div className="message-text flex items-center gap-2">
                        <div className="flex gap-1.5">
                          <span className="h-2 w-2 animate-bounce rounded-full bg-orange-400" />
                          <span className="h-2 w-2 animate-bounce rounded-full bg-orange-400 [animation-delay:150ms]" />
                          <span className="h-2 w-2 animate-bounce rounded-full bg-orange-400 [animation-delay:300ms]" />
                        </div>
                        <span className="text-zinc-400">Genie is thinking...</span>
                      </div>
                    </div>
                  </motion.div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}

            {/* Error message */}
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="mx-auto my-2 w-full max-w-2xl px-4 flex items-center justify-between gap-3 rounded-xl border border-red-500/20 bg-red-500/[0.07] p-3 text-sm text-red-300"
              >
                <div className="flex items-center gap-2">
                  <AlertCircle size={18} className="shrink-0" />
                  <span>{error}</span>
                </div>
                {!token && (
                  <button
                    type="button"
                    disabled={sessionLoading}
                    onClick={() => void createUserSession(true)}
                    className="shrink-0 rounded-lg bg-red-500/20 px-3 py-1 text-xs font-semibold text-red-200 hover:bg-red-500/30"
                  >
                    {sessionLoading ? 'Connecting...' : 'Retry'}
                  </button>
                )}
              </motion.div>
            )}

            {/* Chat composer */}
            <div className="composer-area">
              {/* Status line */}
              <motion.div
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex flex-wrap items-center justify-center gap-2 px-4 text-center text-[11px] text-zinc-600"
              >
                {!token
                  ? 'Connecting to Genie...'
                  : voiceMode
                    ? isListening
                      ? '🎤 Listening... speak to Genie'
                      : loading
                        ? '⏳ Genie is responding...'
                        : '🎙️ Hands-free mode active'
                    : userLocation
                      ? '📍 GPS enabled · Ask Genie to find restaurants near you'
                      : '📍 Enable GPS to discover nearby restaurants'}
              </motion.div>

              {/* Composer input */}
              <form
                onSubmit={(event) => {
                  event.preventDefault()
                  void sendMessage()
                }}
                className="composer-input-group"
              >
                <input
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder={
                    voiceMode
                      ? isListening
                        ? 'Listening... speak now'
                        : 'Hands-free mode active'
                      : 'Tell Genie what you are craving...'
                  }
                  disabled={!token || loading || voiceMode}
                  className="composer-input"
                />

                <div className="composer-actions">
                  <button
                    type="button"
                    onClick={toggleListening}
                    disabled={!voiceSupported || !token || loading}
                    aria-label={voiceMode ? 'Stop voice mode' : 'Start voice mode'}
                    title={voiceMode ? 'Stop hands-free mode' : 'Start hands-free mode'}
                    className={`composer-button ${
                      voiceMode
                        ? 'animate-pulse border-red-500/40 bg-red-500/10 text-red-400'
                        : ''
                    }`}
                  >
                    {voiceMode ? <MicOff size={19} /> : <Mic size={19} />}
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setVoiceEnabled((previous) => {
                        const next = !previous
                        if (!next) window.speechSynthesis?.cancel()
                        return next
                      })
                    }}
                    aria-label={voiceEnabled ? 'Mute Genie voice' : 'Enable Genie voice'}
                    title={voiceEnabled ? 'Mute Genie voice' : 'Enable Genie voice'}
                    className={`composer-button hidden sm:flex ${
                      voiceEnabled ? 'text-orange-400' : 'text-zinc-500'
                    }`}
                  >
                    {voiceEnabled ? <Volume2 size={19} /> : <VolumeX size={19} />}
                  </button>

                  <button
                    type="submit"
                    disabled={!token || loading || !message.trim() || voiceMode}
                    aria-label="Send message"
                    className="composer-button send"
                  >
                    <Send size={19} />
                  </button>
                </div>
              </form>
            </div>
          </div>
        </section>
      ) : view === 'map' ? (
        <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
          <RestaurantMapPage
            token={token}
            userLocation={userLocation}
            onRequestLocation={requestLocation}
            onCartUpdated={() => void fetchCart()}
            userCity="Hyderabad"
          />
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto">
          <OrderHistory
            token={token}
            onContinueShopping={() => setView('chat')}
          />
        </div>
      )}
    </main>
  )
}

export default App
