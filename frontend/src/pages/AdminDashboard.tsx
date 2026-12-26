import { useEffect, useState } from 'react'
import { Users, Store, ShoppingCart, TrendingUp, AlertCircle, Loader, LogOut } from 'lucide-react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

type AdminStats = {
  total_users: number
  total_restaurants: number
  total_orders: number
  revenue_total: number
  recent_orders: Array<{
    order_id: string
    checkout_id: string
    user_id: string
    total: number
    status: string
    created_at: string
  }>
}

export function AdminDashboard() {
  const navigate = useNavigate()
  const [token, setToken] = useState('')
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Get token from localStorage
  useEffect(() => {
    const storedToken = localStorage.getItem('authToken')
    if (!storedToken) {
      navigate('/')
      return
    }
    setToken(storedToken)
  }, [navigate])

  // Fetch stats
  useEffect(() => {
    if (!token) return

    const fetchStats = async () => {
      setLoading(true)
      setError('')

      try {
        const response = await fetch(`${API_URL}/api/admin/stats`, {
          headers: { Authorization: `Bearer ${token}` },
        })

        const data = await response.json()

        if (!response.ok) {
          if (response.status === 403) {
            setError('Admin access denied. This page requires admin privileges.')
            setTimeout(() => navigate('/'), 3000)
            return
          }
          throw new Error(data.detail || 'Failed to fetch stats')
        }

        setStats(data)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load stats')
      } finally {
        setLoading(false)
      }
    }

    void fetchStats()
  }, [token, navigate])

  const formatCurrency = (amount: number) => `₹${Number(amount || 0).toFixed(2)}`
  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return date.toLocaleDateString('en-IN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  const handleLogout = () => {
    localStorage.removeItem('authToken')
    navigate('/')
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[#09090b] text-white flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader size={40} className="text-orange-400 animate-spin" />
          <p className="text-lg text-zinc-400">Loading admin dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#09090b] text-white">
      {/* Header */}
      <nav className="sticky top-0 z-20 border-b border-white/[0.07] bg-[#09090b]/85 backdrop-blur-2xl">
        <div className="container-wide mx-auto flex items-center justify-between px-safe py-4">
          <div>
            <h1 className="text-4xl font-bold">
              Twiggy <span className="text-orange-400">Admin</span>
            </h1>
            <p className="text-sm text-zinc-500 mt-2">Dashboard & Analytics</p>
          </div>
          <button
            onClick={handleLogout}
            className="btn-secondary flex items-center gap-2"
          >
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </nav>

      {/* Main content */}
      <main className="container-wide mx-auto px-safe py-8">
        {error && (
          <div className="mb-6 flex items-center gap-4 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-base text-red-300">
            <AlertCircle size={20} className="shrink-0" />
            {error}
          </div>
        )}

        {stats && (
          <>
            {/* Stats cards grid */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ staggerChildren: 0.1 }}
              className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8"
            >
              {/* Total users */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                whileHover={{ y: -4 }}
                className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-blue-500/10 via-blue-500/5 to-transparent p-6 hover:border-blue-500/30 transition group"
              >
                <div className="flex items-center justify-between mb-5">
                  <h3 className="text-base font-semibold text-zinc-400">Total Users</h3>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-blue-500/20 text-blue-400 group-hover:bg-blue-500/30 transition">
                    <Users size={20} />
                  </div>
                </div>
                <motion.p
                  initial={{ scale: 0.8 }}
                  animate={{ scale: 1 }}
                  className="text-4xl font-bold text-white"
                >
                  {stats.total_users}
                </motion.p>
                <p className="mt-3 text-sm text-zinc-500">Active users on platform</p>
              </motion.div>

              {/* Total restaurants */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                whileHover={{ y: -4 }}
                className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-purple-500/10 via-purple-500/5 to-transparent p-6 hover:border-purple-500/30 transition group"
              >
                <div className="flex items-center justify-between mb-5">
                  <h3 className="text-base font-semibold text-zinc-400">Restaurants</h3>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-purple-500/20 text-purple-400 group-hover:bg-purple-500/30 transition">
                    <Store size={20} />
                  </div>
                </div>
                <motion.p
                  initial={{ scale: 0.8 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.1 }}
                  className="text-4xl font-bold text-white"
                >
                  {stats.total_restaurants}
                </motion.p>
                <p className="mt-3 text-sm text-zinc-500">Partner restaurants</p>
              </motion.div>

              {/* Total orders */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                whileHover={{ y: -4 }}
                className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-emerald-500/10 via-emerald-500/5 to-transparent p-6 hover:border-emerald-500/30 transition group"
              >
                <div className="flex items-center justify-between mb-5">
                  <h3 className="text-base font-semibold text-zinc-400">Total Orders</h3>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-400 group-hover:bg-emerald-500/30 transition">
                    <ShoppingCart size={20} />
                  </div>
                </div>
                <motion.p
                  initial={{ scale: 0.8 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.2 }}
                  className="text-4xl font-bold text-white"
                >
                  {stats.total_orders}
                </motion.p>
                <p className="mt-3 text-sm text-zinc-500">All-time orders</p>
              </motion.div>

              {/* Revenue */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                whileHover={{ y: -4 }}
                className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-orange-500/10 via-orange-500/5 to-transparent p-6 hover:border-orange-500/30 transition group"
              >
                <div className="flex items-center justify-between mb-5">
                  <h3 className="text-base font-semibold text-zinc-400">Revenue</h3>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-orange-500/20 text-orange-400 group-hover:bg-orange-500/30 transition">
                    <TrendingUp size={20} />
                  </div>
                </div>
                <motion.p
                  initial={{ scale: 0.8 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.3 }}
                  className="text-4xl font-bold text-white"
                >
                  {formatCurrency(stats.revenue_total)}
                </motion.p>
                <p className="mt-3 text-sm text-zinc-500">Total revenue generated</p>
              </motion.div>
            </motion.div>

            {/* Recent orders table */}
            <div className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-white/[0.08] to-white/[0.03] overflow-hidden">
              <div className="border-b border-white/[0.07] px-safe py-6">
                <h2 className="text-2xl font-semibold text-white">Recent Orders</h2>
                <p className="text-base text-zinc-500 mt-2">Last 5 orders placed</p>
              </div>

              {stats.recent_orders && stats.recent_orders.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="border-b border-white/[0.05] bg-white/[0.02]">
                      <tr>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-zinc-400">
                          Order ID
                        </th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-zinc-400">
                          User ID
                        </th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-zinc-400">
                          Total
                        </th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-zinc-400">
                          Status
                        </th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-zinc-400">
                          Date
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.05]">
                      {stats.recent_orders.map((order) => (
                        <tr
                          key={order.order_id}
                          className="hover:bg-white/[0.02] transition"
                        >
                          <td className="px-6 py-5 text-base font-mono text-zinc-300">
                            {order.order_id.slice(0, 8)}...
                          </td>
                          <td className="px-6 py-5 text-base font-mono text-zinc-400">
                            {order.user_id.slice(0, 8)}...
                          </td>
                          <td className="px-6 py-5 text-base font-semibold text-orange-400">
                            {formatCurrency(order.total)}
                          </td>
                          <td className="px-6 py-5 text-base">
                            <span
                              className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
                                order.status === 'DELIVERED'
                                  ? 'bg-emerald-500/20 text-emerald-300'
                                  : order.status === 'CANCELLED'
                                    ? 'bg-red-500/20 text-red-300'
                                    : 'bg-blue-500/20 text-blue-300'
                              }`}
                            >
                              {order.status}
                            </span>
                          </td>
                          <td className="px-6 py-5 text-base text-zinc-500">
                            {formatDate(order.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="p-8 text-center">
                  <p className="text-base text-zinc-500">No orders yet</p>
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  )
}
