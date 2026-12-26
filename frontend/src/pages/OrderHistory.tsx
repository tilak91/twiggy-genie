import { useEffect, useState } from 'react'
import { ArrowRight, Clock, AlertCircle, ShoppingBag, Loader, Calendar, MapPin } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import AuthService from '../services/authService'
import '../styles/OrderHistory.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

interface OrderItem {
  name: string
  quantity: number
  price: number
  subtotal: number
}

interface RestaurantOrder {
  restaurant_id: string
  restaurant_name: string
  items: OrderItem[]
  total: number
}

interface Order {
  order_id: string
  checkout_id: string
  status: string
  total: number
  created_at: string
  restaurants: RestaurantOrder[]
  items_count: number
}

type LoadingState = 'idle' | 'loading' | 'error' | 'success'

interface OrderHistoryProps {
  token?: string
  onContinueShopping?: () => void
}

export function OrderHistory({ token: propToken, onContinueShopping }: OrderHistoryProps = {}) {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState<LoadingState>('idle')
  const [error, setError] = useState<string | null>(null)
  const [limit] = useState(10)
  const [skip, setSkip] = useState(0)

  useEffect(() => {
    void fetchOrderHistory()
  }, [skip, propToken])

  async function fetchOrderHistory() {
    setLoading('loading')
    setError(null)

    try {
      const token = propToken || AuthService.getToken() || localStorage.getItem('token')

      if (!token) {
        setError('Please log in to view your order history')
        setLoading('error')
        return
      }

      const response = await fetch(
        `${API_URL}/api/orders/history?limit=${limit}&skip=${skip}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
        }
      )

      if (!response.ok) {
        if (response.status === 401) {
          setError('Session expired. Please log in again.')
        } else {
          setError('Failed to load order history')
        }
        setLoading('error')
        return
      }

      const data = await response.json()
      setOrders(data)
      setLoading('success')
    } catch (err) {
      setError('Failed to fetch orders. Please try again.')
      setLoading('error')
      console.error(err)
    }
  }

  function getStatusColor(status: string): string {
    switch (status.toUpperCase()) {
      case 'PLACED':
        return 'status-placed'
      case 'ACCEPTED':
        return 'status-accepted'
      case 'PREPARING':
        return 'status-preparing'
      case 'READY':
        return 'status-ready'
      case 'OUT_FOR_DELIVERY':
        return 'status-delivery'
      case 'DELIVERED':
        return 'status-delivered'
      case 'CANCELLED':
        return 'status-cancelled'
      default:
        return 'status-unknown'
    }
  }

  function getStatusLabel(status: string): string {
    return status
      .replace(/_/g, ' ')
      .split(' ')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(' ')
  }

  function getStatusBadgeClasses(status: string): string {
    switch (status.toUpperCase()) {
      case 'PLACED':
        return 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
      case 'ACCEPTED':
        return 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
      case 'PREPARING':
        return 'bg-amber-500/20 text-amber-300 border border-amber-500/30 animate-pulse'
      case 'READY':
        return 'bg-green-500/20 text-green-300 border border-green-500/30'
      case 'OUT_FOR_DELIVERY':
        return 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
      case 'DELIVERED':
        return 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
      case 'CANCELLED':
        return 'bg-red-500/20 text-red-300 border border-red-500/30'
      default:
        return 'bg-zinc-500/20 text-zinc-300 border border-zinc-500/30'
    }
  }

  function formatDate(dateString: string): string {
    const date = new Date(dateString)
    return date.toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  function handleReorder(order: Order) {
    // TODO: Implement reorder workflow
    console.log('Reorder:', order)
    alert('Reorder feature coming soon!')
  }

  if (loading === 'loading' && orders.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#09090b] to-[#111114] text-white">
        <div className="flex items-center justify-center min-h-screen">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="flex flex-col items-center gap-4 text-center"
          >
            <div className="relative">
              <div className="absolute inset-0 rounded-full bg-orange-500/20 blur-xl animate-pulse" />
              <Loader className="relative h-16 w-16 text-orange-400 animate-spin" />
            </div>
            <p className="text-lg text-zinc-400 font-medium">Loading your order history...</p>
          </motion.div>
        </div>
      </div>
    )
  }

  if (loading === 'error') {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#09090b] to-[#111114] text-white">
        <div className="flex items-center justify-center min-h-screen px-safe">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col items-center gap-4 text-center max-w-md"
          >
            <div className="flex h-20 w-20 items-center justify-center rounded-full bg-red-500/10 text-red-400">
              <AlertCircle size={40} />
            </div>
            <p className="text-xl font-semibold">{error}</p>
            <button
              onClick={() => fetchOrderHistory()}
              className="btn-primary"
            >
              Try Again
            </button>
          </motion.div>
        </div>
      </div>
    )
  }

  if (orders.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#09090b] to-[#111114] text-white">
        <div className="flex items-center justify-center min-h-screen px-safe">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col items-center gap-4 text-center max-w-md"
          >
            <div className="flex h-24 w-24 items-center justify-center rounded-full bg-orange-500/10 text-orange-400">
              <ShoppingBag size={48} />
            </div>
            <h2 className="text-3xl font-bold text-white">No Orders Yet</h2>
            <p className="text-lg text-zinc-400">Start ordering delicious food from your favorite restaurants</p>
            {onContinueShopping ? (
              <button
                type="button"
                onClick={onContinueShopping}
                className="btn-primary"
              >
                Continue Shopping
              </button>
            ) : (
              <a
                href="/"
                className="btn-primary"
              >
                Continue Shopping
              </a>
            )}
          </motion.div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#09090b] via-[#09090b] to-[#111114] text-white">
      {/* Background decoration */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-40 -top-40 h-96 w-96 rounded-full bg-orange-600/[0.07] blur-[120px] animate-pulse" />
        <div className="absolute -right-40 bottom-0 h-96 w-96 rounded-full bg-orange-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="sticky top-0 z-20 border-b border-white/[0.07] bg-gradient-to-b from-[#09090b]/95 to-[#09090b]/80 backdrop-blur-2xl"
        >
          <div className="container-wide mx-auto px-safe py-6">
            <h1 className="text-4xl md:text-5xl font-bold text-white mb-2">Order History</h1>
            <p className="text-base text-zinc-400">
              {orders.length} order{orders.length !== 1 ? 's' : ''} · Track and manage your orders
            </p>
          </div>
        </motion.div>

        {/* Orders Grid */}
        <div className="container-wide mx-auto px-safe py-8">
          <AnimatePresence>
            <div className="space-y-4">
              {orders.map((order, index) => (
                <motion.div
                  key={order.order_id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  whileHover={{ y: -2 }}
                  className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-white/[0.08] to-white/[0.03] overflow-hidden hover:border-orange-500/30 transition group"
                >
                  {/* Order header */}
                  <div className="px-safe py-6 border-b border-white/[0.05]">
                    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                      <div>
                        <div className="flex items-center gap-3 mb-3">
                          <h3 className="text-2xl font-bold text-white">Order #{order.order_id.slice(-8).toUpperCase()}</h3>
                          <motion.span
                            initial={{ scale: 0.8, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            className={`px-3 py-1 rounded-full text-sm font-semibold inline-block ${getStatusBadgeClasses(order.status)}`}
                          >
                            {getStatusLabel(order.status)}
                          </motion.span>
                        </div>
                        <div className="flex items-center gap-4 text-base text-zinc-400">
                          <div className="flex items-center gap-2">
                            <Calendar size={18} />
                            {formatDate(order.created_at)}
                          </div>
                          <div className="flex items-center gap-2">
                            <ShoppingBag size={18} />
                            {order.items_count} item{order.items_count !== 1 ? 's' : ''}
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-sm text-zinc-400 mb-2">Total</div>
                        <div className="text-3xl font-bold bg-gradient-to-r from-orange-400 to-orange-500 bg-clip-text text-transparent">
                          ₹{order.total.toFixed(2)}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Restaurants and items */}
                  <div className="px-safe py-6 space-y-4 max-h-96 overflow-y-auto">
                    {order.restaurants.map((restaurant, idx) => (
                      <motion.div
                        key={idx}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.05 }}
                        className="rounded-lg bg-white/[0.03] border border-white/[0.05] p-4 hover:bg-white/[0.05] transition"
                      >
                        <div className="flex items-center gap-3 mb-4">
                          <MapPin size={18} className="text-orange-400" />
                          <h3 className="font-semibold text-base text-white">{restaurant.restaurant_name}</h3>
                        </div>

                        <div className="space-y-3 ml-6">
                          {restaurant.items.map((item, itemIdx) => (
                            <div
                              key={itemIdx}
                              className="flex items-center justify-between text-sm text-zinc-300"
                            >
                              <div>
                                <span className="font-medium">{item.name}</span>
                                <span className="text-zinc-500 ml-2">× {item.quantity}</span>
                              </div>
                              <span className="font-medium text-orange-400">₹{(item.price * item.quantity).toFixed(2)}</span>
                            </div>
                          ))}
                        </div>

                        <div className="flex items-center justify-between mt-4 pt-4 border-t border-white/[0.05] text-base">
                          <span className="text-zinc-400">Subtotal</span>
                          <span className="font-semibold text-orange-400">₹{restaurant.total.toFixed(2)}</span>
                        </div>
                      </motion.div>
                    ))}
                  </div>

                  {/* Footer */}
                  <div className="px-safe py-4 border-t border-white/[0.05] bg-white/[0.02] flex items-center justify-between">
                    <div className="text-sm text-zinc-500">
                      {order.restaurants.length} restaurant{order.restaurants.length !== 1 ? 's' : ''}
                    </div>
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={() => handleReorder(order)}
                      className="btn-primary flex items-center gap-2"
                    >
                      <ArrowRight size={16} />
                      Reorder
                    </motion.button>
                  </div>
                </motion.div>
              ))}
            </div>
          </AnimatePresence>
        </div>

        {/* Pagination */}
        <div className="container-wide mx-auto px-safe py-8">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 p-4 rounded-lg border border-white/[0.08] bg-white/[0.02]">
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setSkip(Math.max(0, skip - limit))}
              disabled={skip === 0}
              className="btn-secondary"
            >
              ← Previous
            </motion.button>

            <span className="text-sm text-zinc-400 text-center">
              Showing {skip + 1} - {Math.min(skip + limit, skip + orders.length)} orders
            </span>

            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setSkip(skip + limit)}
              disabled={orders.length < limit}
              className="btn-secondary"
            >
              Next →
            </motion.button>
          </div>
        </div>
      </div>
    </div>
  )
}
