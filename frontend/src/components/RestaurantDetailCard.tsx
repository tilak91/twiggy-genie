import React from 'react'
import { MapPin, Phone, Globe, Clock, ChefHat, Star, X } from 'lucide-react'
import { motion } from 'framer-motion'
import type { Restaurant } from './RestaurantMap'

interface RestaurantDetailCardProps {
  restaurant: Restaurant
  onViewMenu?: () => void
  onAddToCart?: () => void
  onClose?: () => void
}

export const RestaurantDetailCard: React.FC<RestaurantDetailCardProps> = ({
  restaurant,
  onViewMenu,
  onAddToCart,
  onClose,
}) => {
  const isMongoDB = restaurant.source === 'MongoDB'
  const isOrderable = restaurant.is_orderable

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-end sm:items-center justify-center z-50 p-4"
    >
      <motion.div
        initial={{ y: 500, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        exit={{ y: 500, opacity: 0 }}
        transition={{ type: 'spring', damping: 30, stiffness: 300 }}
        className="bg-gradient-to-b from-[#1f1f24] to-[#17171b] rounded-t-3xl sm:rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto border border-white/[0.08]"
      >
        {/* Header */}
        <div className="sticky top-0 z-20 bg-gradient-to-r from-orange-500/20 via-orange-500/10 to-transparent text-white px-safe py-6 flex items-start justify-between border-b border-white/[0.07]">
          <div className="flex-1">
            <h2 className="text-3xl font-bold mb-3 leading-tight">{restaurant.name}</h2>
            <div className="flex items-center gap-2 flex-wrap">
              <motion.span
                initial={{ scale: 0.8 }}
                animate={{ scale: 1 }}
                className={`inline-block px-3 py-1 rounded-full text-xs font-medium ${
                  isMongoDB
                    ? 'bg-green-500/20 text-green-300 border border-green-500/30'
                    : 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                }`}
              >
                {isMongoDB ? '🍽️ MongoDB' : '🗺️ OpenStreetMap'}
              </motion.span>
              {isOrderable && (
                <span className="inline-block px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                  ✓ Orderable
                </span>
              )}
              {!isOrderable && isMongoDB && (
                <span className="inline-block px-3 py-1 rounded-full text-xs font-medium bg-zinc-500/20 text-zinc-300">
                  📋 Menu Available
                </span>
              )}
              {!isOrderable && !isMongoDB && (
                <span className="inline-block px-3 py-1 rounded-full text-xs font-medium bg-zinc-500/20 text-zinc-300">
                  👁️ Discovery Only
                </span>
              )}
            </div>
          </div>
          {onClose && (
            <motion.button
              whileHover={{ rotate: 90 }}
              whileTap={{ scale: 0.9 }}
              onClick={onClose}
              aria-label="Close details"
              className="ml-4 p-2 rounded-full hover:bg-white/10 transition text-zinc-400"
            >
              <X size={24} />
            </motion.button>
          )}
        </div>

        {/* Content */}
        <div className="px-safe py-6 space-y-6">
          {/* Distance and Rating */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-4"
          >
            {restaurant.distance_km !== undefined && (
              <div className="p-4 rounded-lg bg-white/[0.03] border border-white/[0.07] hover:border-orange-500/30 transition">
                <MapPin className="w-6 h-6 text-orange-400 mb-3" />
                <p className="text-xs text-zinc-500 mb-1">Distance</p>
                <p className="font-semibold text-base text-white">{restaurant.distance_km.toFixed(1)} km</p>
              </div>
            )}

            {restaurant.rating && (
              <div className="p-4 rounded-lg bg-white/[0.03] border border-white/[0.07] hover:border-yellow-500/30 transition">
                <Star className="w-6 h-6 text-yellow-400 mb-3 fill-current" />
                <p className="text-xs text-zinc-500 mb-1">Rating</p>
                <p className="font-semibold text-base text-white">{restaurant.rating}</p>
              </div>
            )}

            {restaurant.cuisine && (
              <div className="p-4 rounded-lg bg-white/[0.03] border border-white/[0.07] hover:border-orange-500/30 transition">
                <ChefHat className="w-6 h-6 text-orange-400 mb-3" />
                <p className="text-xs text-zinc-500 mb-1">Cuisine</p>
                <p className="font-semibold text-base text-white truncate">{restaurant.cuisine}</p>
              </div>
            )}

            {restaurant.price_band && (
              <div className="p-4 rounded-lg bg-white/[0.03] border border-white/[0.07]">
                <p className="text-xs text-zinc-500 mb-1">Price Band</p>
                <p className="font-semibold text-base">
                  {'₹'.repeat(Math.min(restaurant.price_band, 3))}
                </p>
              </div>
            )}
          </motion.div>

          {/* Contact Information */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="border-t border-white/[0.07] pt-6 space-y-4"
          >
            {restaurant.phone && (
              <a
                href={`tel:${restaurant.phone}`}
                className="flex items-center gap-4 p-4 hover:bg-white/[0.05] rounded-lg transition group"
              >
                <Phone className="w-6 h-6 text-green-400 shrink-0" />
                <div>
                  <p className="text-xs text-zinc-500 mb-1">Phone</p>
                  <p className="font-medium text-base text-orange-400 group-hover:text-orange-300">{restaurant.phone}</p>
                </div>
              </a>
            )}

            {(restaurant.open_hours || restaurant.opening_hours) && (
              <div className="flex items-center gap-4 p-4 bg-white/[0.03] rounded-lg border border-white/[0.07]">
                <Clock className="w-6 h-6 text-purple-400 shrink-0" />
                <div>
                  <p className="text-xs text-zinc-500 mb-1">Hours</p>
                  <p className="font-medium text-base text-white">
                    {restaurant.open_hours || restaurant.opening_hours}
                  </p>
                </div>
              </div>
            )}

            {restaurant.website && (
              <a
                href={restaurant.website}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-4 p-4 hover:bg-white/[0.05] rounded-lg transition group"
              >
                <Globe className="w-6 h-6 text-indigo-400 shrink-0" />
                <div>
                  <p className="text-xs text-zinc-500 mb-1">Website</p>
                  <p className="font-medium text-base text-orange-400 group-hover:text-orange-300 truncate">
                    {restaurant.website}
                  </p>
                </div>
              </a>
            )}
          </motion.div>

          {/* Legend */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="border-t border-white/[0.07] pt-6 bg-white/[0.03] p-4 rounded-lg border border-white/[0.07]"
          >
            <p className="text-sm font-semibold text-white mb-3">Source Information</p>
            <ul className="text-xs text-zinc-400 space-y-2">
              <li>
                <strong className="text-green-400">🟢 MongoDB:</strong> Verified restaurant
                from our database with actual menu items
              </li>
              <li>
                <strong className="text-blue-400">🔵 OpenStreetMap:</strong> Discovered from
                public map data, may have limited menu information
              </li>
              <li>
                <strong className="text-emerald-400">✓ Orderable:</strong> Has menu items in
                our system and ready to accept orders
              </li>
            </ul>
          </motion.div>

          {/* Action Buttons */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
            className="border-t border-white/[0.07] pt-6 space-y-3 flex gap-3"
          >
            {isOrderable && onViewMenu && (
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={onViewMenu}
                className="btn-primary flex-1 flex items-center justify-center gap-2"
              >
                <ChefHat className="w-5 h-5" />
                View Menu
              </motion.button>
            )}

            {onAddToCart && (
              <motion.button
                whileHover={isOrderable ? { scale: 1.05 } : {}}
                whileTap={isOrderable ? { scale: 0.95 } : {}}
                onClick={onAddToCart}
                disabled={!isOrderable}
                className={`btn-secondary flex-1 flex items-center justify-center gap-2 ${
                  !isOrderable && 'opacity-50 cursor-not-allowed'
                }`}
              >
                Add to Cart
              </motion.button>
            )}

            {!isOrderable && (
              <div className="w-full bg-blue-500/10 border border-blue-500/20 text-blue-300 p-3 rounded-lg text-sm text-center">
                {isMongoDB
                  ? 'Menu items not currently available'
                  : 'Discovery-only location'}
              </div>
            )}
          </motion.div>

          {/* Disclaimer */}
          {!isMongoDB && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="bg-amber-500/10 border border-amber-500/20 p-4 rounded-lg text-sm text-amber-300"
            >
              <p>
                <strong>Note:</strong> This is an OSM discovery. Information may be incomplete
                or outdated. Contact the restaurant directly for current menu and pricing.
              </p>
            </motion.div>
          )}
        </div>
      </motion.div>
    </motion.div>
  )
}
