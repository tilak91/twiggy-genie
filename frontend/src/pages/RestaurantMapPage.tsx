import { useEffect, useState } from 'react'
import { Search, MapPin, AlertCircle, Loader, X, Plus, Flame, Clock, Check } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { RestaurantMap, type Restaurant, type UserLocation } from '../components/RestaurantMap'
import { RestaurantDetailCard } from '../components/RestaurantDetailCard'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

interface MenuDish {
  id: string
  restaurant_id: string
  name: string
  price: number
  veg_type?: string
  jain_friendly?: boolean
  spice_level?: number
  prep_minutes?: number
  rating?: number
  allergens?: string[]
}

interface MapPageProps {
  token: string
  userLocation?: UserLocation | null
  onRequestLocation?: () => void
  onCartUpdated?: () => void
  userCity?: string
}

export const RestaurantMapPage: React.FC<MapPageProps> = ({
  token,
  userLocation,
  onRequestLocation,
  onCartUpdated,
  userCity = 'Hyderabad',
}) => {
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(null)
  const [cuisineFilter, setCuisineFilter] = useState('')
  const [distanceFilter, setDistanceFilter] = useState(50)
  const [orderableOnly, setOrderableOnly] = useState(false)

  // Real menu browsing state (replaces alert stubs)
  const [menuRestaurant, setMenuRestaurant] = useState<Restaurant | null>(null)
  const [menuDishes, setMenuDishes] = useState<MenuDish[]>([])
  const [menuLoading, setMenuLoading] = useState(false)
  const [menuError, setMenuError] = useState<string | null>(null)
  const [addingDishId, setAddingDishId] = useState<string | null>(null)
  const [addedDishId, setAddedDishId] = useState<string | null>(null)
  const [cartFeedback, setCartFeedback] = useState<string | null>(null)

  // Fetch restaurants based on user location
  useEffect(() => {
    const fetchRestaurants = async () => {
      if (!token) return

      setLoading(true)
      setError(null)

      try {
        let url: string

        if (userLocation) {
          // Use geolocation endpoint
          url = `${API_URL}/api/restaurants/nearby?latitude=${userLocation.latitude}&longitude=${userLocation.longitude}`
          if (cuisineFilter) {
            url += `&cuisine=${encodeURIComponent(cuisineFilter)}`
          }
        } else {
          // Fallback to city-based search
          url = `${API_URL}/api/restaurants/search`
          if (cuisineFilter) {
            url += `?cuisine=${encodeURIComponent(cuisineFilter)}`
          }
        }

        const response = await fetch(url, {
          headers: { Authorization: `Bearer ${token}` },
        })

        if (!response.ok) {
          throw new Error(`Failed to fetch restaurants (${response.status})`)
        }

        const data = await response.json()

        // Filter by distance if location available
        let filtered = data.restaurants || []

        if (userLocation && distanceFilter < 50) {
          filtered = filtered.filter(
            (r: Restaurant) => (r.distance_km || 0) <= distanceFilter
          )
        }

        setRestaurants(filtered)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch restaurants')
        setRestaurants([])
      } finally {
        setLoading(false)
      }
    }

    fetchRestaurants()
  }, [token, userLocation?.latitude, userLocation?.longitude, cuisineFilter, distanceFilter])

  const handleRequestLocation = () => {
    if (onRequestLocation) {
      onRequestLocation()
    }
  }

  const handleViewMenu = async (restaurant: Restaurant) => {
    const restId = (restaurant as Restaurant & { restaurant_id?: string }).restaurant_id || restaurant.id
    if (!restId || !restaurant.is_orderable) {
      setMenuError('This restaurant does not have a verified stored menu.')
      return
    }
    setSelectedRestaurant(null)
    setMenuRestaurant(restaurant)
    setMenuDishes([])
    setMenuError(null)
    setCartFeedback(null)
    setMenuLoading(true)

    try {
      const response = await fetch(`${API_URL}/api/menu/${encodeURIComponent(restId)}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(data.detail || `Failed to load menu (${response.status})`)
      }
      setMenuDishes(Array.isArray(data.dishes) ? data.dishes : [])
    } catch (err) {
      setMenuError(err instanceof Error ? err.message : 'Unable to load menu')
    } finally {
      setMenuLoading(false)
    }
  }

  const handleAddToCart = (restaurant: Restaurant) => {
    void handleViewMenu(restaurant)
  }

  const handleAddDishToCart = async (dish: MenuDish) => {
    if (!token) return
    setAddingDishId(dish.id)
    setCartFeedback(null)
    setMenuError(null)

    try {
      const response = await fetch(`${API_URL}/api/cart/add`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ dish_id: dish.id, quantity: 1 }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(data.detail || 'Could not add dish to cart')
      }
      setAddedDishId(dish.id)
      setCartFeedback(`Added ${dish.name} to your cart.`)
      onCartUpdated?.()
      window.setTimeout(() => {
        setAddedDishId((current) => (current === dish.id ? null : current))
      }, 2000)
    } catch (err) {
      setMenuError(err instanceof Error ? err.message : 'Could not add dish to cart')
    } finally {
      setAddingDishId(null)
    }
  }

  const visibleRestaurants = orderableOnly
    ? restaurants.filter((r) => r.is_orderable)
    : restaurants

  const orderableCount = restaurants.filter((r) => r.is_orderable).length

  return (
    <div className="w-full flex-1 min-h-0 flex flex-col bg-gradient-to-b from-[#09090b] to-[#111114] overflow-hidden">
      {/* Background decoration */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute -left-40 -top-40 h-96 w-96 rounded-full bg-orange-600/[0.07] blur-[120px] animate-pulse" />
        <div className="absolute -right-40 bottom-0 h-96 w-96 rounded-full bg-orange-500/[0.05] blur-[120px]" />
      </div>

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative z-10 bg-gradient-to-b from-[#09090b]/95 to-[#09090b]/80 backdrop-blur-2xl border-b border-white/[0.07] shadow-lg"
      >
        <div className="container-wide mx-auto px-safe py-6">
          <div className="mb-6">
            <h1 className="text-4xl md:text-5xl font-bold text-white mb-2">🗺️ Restaurant Map</h1>
            <p className="text-base text-zinc-400">Discover restaurants near you</p>
          </div>

          {/* Controls */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Location Status */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center gap-4 p-4 bg-gradient-to-r from-blue-500/10 to-blue-500/5 rounded-xl border border-blue-500/20 hover:border-blue-500/40 transition"
            >
              <MapPin className="w-6 h-6 text-blue-400 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                {userLocation ? (
                  <p className="text-base font-medium text-blue-300">
                    📍 Location enabled
                  </p>
                ) : (
                  <div>
                    <p className="text-base font-medium text-zinc-300">Location disabled</p>
                    <button
                      onClick={handleRequestLocation}
                      className="text-sm text-blue-400 hover:text-blue-300 font-semibold mt-1 transition"
                    >
                      Enable GPS →
                    </button>
                  </div>
                )}
              </div>
            </motion.div>

            {/* Cuisine Filter */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 }}
              className="relative"
            >
              <input
                type="text"
                placeholder="Filter by cuisine..."
                value={cuisineFilter}
                onChange={(e) => setCuisineFilter(e.target.value)}
                className="w-full px-4 py-3 rounded-xl border border-white/10 bg-white/[0.03] text-base text-white placeholder:text-zinc-500 focus:border-orange-500/40 focus:bg-white/[0.05] transition"
              />
              <Search className="absolute right-4 top-3.5 w-5 h-5 text-zinc-500 pointer-events-none" />
            </motion.div>

            {/* Distance Filter */}
            {userLocation && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
              >
                <label className="block text-base font-medium text-zinc-300 mb-2">
                  Max Distance: <span className="text-orange-400">{distanceFilter} km</span>
                </label>
                <input
                  type="range"
                  min="1"
                  max="50"
                  value={distanceFilter}
                  onChange={(e) => setDistanceFilter(Number(e.target.value))}
                  className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-orange-500"
                />
              </motion.div>
            )}
          </div>

          {/* Results Info & Orderable Filter */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.15 }}
            className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm text-zinc-400"
          >
            <div>
              {loading ? (
                <span className="flex items-center gap-2">
                  <Loader className="w-4 h-4 animate-spin" />
                  Loading restaurants...
                </span>
              ) : visibleRestaurants.length > 0 ? (
                <span>
                  Showing <span className="font-semibold text-white">{visibleRestaurants.length}</span> restaurants
                  {userLocation && ` near you`}
                  {cuisineFilter && ` for "${cuisineFilter}"`}
                </span>
              ) : (
                <span className="text-red-400">No restaurants found</span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setOrderableOnly(false)}
                className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
                  !orderableOnly
                    ? 'border-orange-500/40 bg-orange-500/15 text-orange-300'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:text-white'
                }`}
              >
                All ({restaurants.length})
              </button>
              <button
                type="button"
                onClick={() => setOrderableOnly(true)}
                className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
                  orderableOnly
                    ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                    : 'border-white/10 bg-white/[0.03] text-zinc-400 hover:text-white'
                }`}
              >
                Orderable Only ({orderableCount})
              </button>
            </div>
          </motion.div>
        </div>
      </motion.div>

      {/* Map Container and Sidebar */}
      <div className="flex-1 min-h-0 flex gap-4 p-4 overflow-hidden relative z-10">
        {/* Map */}
        <motion.div
          initial={{ opacity: 0, scale: 0.99 }}
          animate={{ opacity: 1, scale: 1 }}
          className="flex-1 min-w-0 min-h-0"
        >
          <RestaurantMap
            restaurants={visibleRestaurants}
            userLocation={userLocation}
            onRestaurantSelect={setSelectedRestaurant}
            loading={loading}
            error={error}
          />
        </motion.div>

        {/* Desktop Restaurant List Sidebar */}
        <AnimatePresence>
          {visibleRestaurants.length > 0 && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="hidden lg:flex lg:w-96 min-h-0 flex-col bg-white/[0.03] backdrop-blur rounded-2xl border border-white/[0.08] overflow-hidden hover:border-white/[0.1] transition"
            >
              <div className="bg-gradient-to-r from-orange-500/20 to-orange-500/5 text-white px-4 py-4 font-bold border-b border-white/[0.07] flex items-center gap-3">
                <MapPin size={20} className="text-orange-400" />
                Nearby Restaurants
                <span className="ml-auto text-sm font-normal text-zinc-400">
                  {visibleRestaurants.length}
                </span>
              </div>
              <div className="flex-1 overflow-y-auto">
                {visibleRestaurants.slice(0, 50).map((restaurant, index) => (
                  <motion.div
                    key={restaurant.id || restaurant.osm_id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.03 }}
                    onClick={() => setSelectedRestaurant(restaurant)}
                    className={`p-4 cursor-pointer transition border-b border-white/[0.05] hover:bg-white/[0.05] ${
                      selectedRestaurant?.id === restaurant.id ||
                      selectedRestaurant?.osm_id === restaurant.osm_id
                        ? 'bg-orange-500/10 border-l-2 border-orange-500'
                        : ''
                    }`}
                  >
                    <div className="font-medium text-base text-white truncate">
                      {restaurant.name}
                    </div>
                    <div className="text-sm text-zinc-400 mt-2 flex gap-2 flex-wrap">
                      {restaurant.distance_km && (
                        <span>📍 {restaurant.distance_km.toFixed(1)} km</span>
                      )}
                      {restaurant.rating && <span>⭐ {restaurant.rating}</span>}
                    </div>
                    {restaurant.is_orderable && (
                      <div className="text-sm text-emerald-400 font-medium mt-2">
                        ✓ Orderable
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Detail Card Modal */}
      <AnimatePresence>
        {selectedRestaurant && (
          <RestaurantDetailCard
            restaurant={selectedRestaurant}
            onViewMenu={() => void handleViewMenu(selectedRestaurant)}
            onAddToCart={() => handleAddToCart(selectedRestaurant)}
            onClose={() => setSelectedRestaurant(null)}
          />
        )}
      </AnimatePresence>

      {/* Real Menu Modal */}
      <AnimatePresence>
        {menuRestaurant && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/70 backdrop-blur-sm p-4"
            onClick={() => setMenuRestaurant(null)}
          >
            <motion.div
              initial={{ y: 40, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={{ y: 40, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-2xl max-h-[85vh] flex flex-col rounded-2xl border border-white/10 bg-[#141418] text-white shadow-2xl overflow-hidden"
            >
              <div className="flex items-start justify-between border-b border-white/[0.07] px-6 py-5">
                <div>
                  <h2 className="text-2xl font-bold">{menuRestaurant.name}</h2>
                  <p className="text-sm text-zinc-400 mt-1">
                    {menuRestaurant.cuisine || 'Menu'} · Verified local menu
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setMenuRestaurant(null)}
                  aria-label="Close menu"
                  className="p-2 rounded-full hover:bg-white/10 text-zinc-400"
                >
                  <X size={20} />
                </button>
              </div>

              <div className="flex-1 overflow-y-auto px-6 py-4 space-y-3">
                {cartFeedback && (
                  <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-300">
                    {cartFeedback}
                  </div>
                )}

                {menuError && (
                  <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300 flex items-center gap-2">
                    <AlertCircle size={16} className="shrink-0" />
                    {menuError}
                  </div>
                )}

                {menuLoading && (
                  <div className="py-12 flex flex-col items-center gap-3 text-zinc-400">
                    <Loader size={28} className="animate-spin text-orange-400" />
                    <p className="text-sm">Loading menu...</p>
                  </div>
                )}

                {!menuLoading && !menuError && menuDishes.length === 0 && (
                  <p className="py-10 text-center text-sm text-zinc-400">
                    No dishes found for this restaurant.
                  </p>
                )}

                {!menuLoading && menuDishes.map((dish) => (
                  <div
                    key={dish.id}
                    className="flex items-center justify-between gap-4 rounded-xl border border-white/[0.08] bg-white/[0.03] p-4"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-semibold text-white">{dish.name}</span>
                        <span
                          className={`text-[11px] px-2 py-0.5 rounded-full border ${
                            dish.veg_type === 'veg'
                              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                              : dish.veg_type === 'egg'
                                ? 'border-amber-500/30 bg-amber-500/10 text-amber-300'
                                : 'border-red-500/30 bg-red-500/10 text-red-300'
                          }`}
                        >
                          {dish.veg_type === 'veg' ? 'Veg' : dish.veg_type === 'egg' ? 'Egg' : 'Non-veg'}
                        </span>
                        {dish.jain_friendly && (
                          <span className="text-[11px] px-2 py-0.5 rounded-full border border-emerald-400/30 bg-emerald-400/10 text-emerald-200">
                            Jain
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-3 mt-1.5 text-xs text-zinc-400 flex-wrap">
                        <span className="font-semibold text-orange-400">₹{Number(dish.price || 0).toFixed(2)}</span>
                        {typeof dish.prep_minutes === 'number' && (
                          <span className="flex items-center gap-1">
                            <Clock size={12} /> {dish.prep_minutes} min
                          </span>
                        )}
                        {typeof dish.spice_level === 'number' && dish.spice_level > 0 && (
                          <span className="flex items-center gap-1">
                            <Flame size={12} className="text-orange-400" /> Spice {dish.spice_level}/5
                          </span>
                        )}
                        {dish.rating !== undefined && <span>⭐ {dish.rating}</span>}
                      </div>
                      {Array.isArray(dish.allergens) && dish.allergens.length > 0 && (
                        <p className="text-[11px] text-amber-300/80 mt-1">
                          Allergens: {dish.allergens.join(', ')}
                        </p>
                      )}
                    </div>

                    <button
                      type="button"
                      disabled={addingDishId === dish.id}
                      onClick={() => void handleAddDishToCart(dish)}
                      className="btn-small shrink-0 flex items-center gap-1.5 bg-orange-500 hover:bg-orange-600 text-white"
                    >
                      {addedDishId === dish.id ? (
                        <>
                          <Check size={14} /> Added
                        </>
                      ) : addingDishId === dish.id ? (
                        <Loader size={14} className="animate-spin" />
                      ) : (
                        <>
                          <Plus size={14} /> Add
                        </>
                      )}
                    </button>
                  </div>
                ))}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Info Banner */}
      {!userLocation && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="relative z-10 bg-gradient-to-r from-amber-500/20 to-amber-500/5 border-t border-amber-500/20 px-safe py-4 text-center text-amber-300 text-base"
        >
          <p>
            💡 Enable location to see restaurants near you! Currently showing restaurants in{' '}
            <strong>{userCity}</strong>
          </p>
        </motion.div>
      )}
    </div>
  )
}
