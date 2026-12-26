import { useEffect, useState } from 'react'
import { Star, AlertCircle, ChefHat } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

type Recommendation = {
  dish_id: string
  dish_name: string
  restaurant_id: string
  restaurant_name: string
  price: number
  rating: number
  reason: string
  image_url?: string
}

type RecommendationsPanelProps = {
  recommendations: Recommendation[]
  loading?: boolean
  error?: string
  onAddToCart?: (dishId: string) => void
}

export function RecommendationsPanel({
  recommendations,
  loading = false,
  error = '',
  onAddToCart,
}: RecommendationsPanelProps) {
  const [scrollPosition, setScrollPosition] = useState(0)

  if (error) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 flex items-center gap-3 text-base text-red-300 backdrop-blur"
      >
        <AlertCircle size={20} />
        {error}
      </motion.div>
    )
  }

  if (loading) {
    return (
      <div className="flex gap-4 overflow-x-auto pb-3">
        {[...Array(3)].map((_, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: i * 0.1 }}
            className="shrink-0 w-80 h-96 rounded-2xl bg-gradient-to-br from-white/[0.08] to-white/[0.03] border border-white/[0.07] animate-pulse"
          />
        ))}
      </div>
    )
  }

  if (!recommendations || recommendations.length === 0) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col items-center justify-center py-16 px-6 rounded-2xl border border-white/[0.07] bg-white/[0.025]"
      >
        <div className="flex h-20 w-20 items-center justify-center rounded-full bg-orange-500/10 text-orange-400 mb-4">
          <ChefHat size={32} />
        </div>
        <h3 className="text-xl font-semibold text-zinc-200">No recommendations yet</h3>
        <p className="text-base text-zinc-500 mt-2 text-center max-w-xs">
          Ask Genie about food you&apos;re craving to get personalized recommendations.
        </p>
      </motion.div>
    )
  }

  return (
    <div className="w-full">
      <div className="flex gap-4 overflow-x-auto pb-4 scroll-smooth">
        <AnimatePresence>
          {recommendations.map((rec, index) => (
            <motion.div
              key={rec.dish_id}
              initial={{ opacity: 0, scale: 0.95, x: 20 }}
              animate={{ opacity: 1, scale: 1, x: 0 }}
              exit={{ opacity: 0, scale: 0.95, x: -20 }}
              transition={{ delay: index * 0.05 }}
              whileHover={{ scale: 1.02, y: -4 }}
              className="shrink-0 w-80 rounded-2xl border border-white/[0.08] bg-gradient-to-br from-white/[0.08] to-white/[0.03] overflow-hidden hover:border-orange-500/30 transition group cursor-pointer"
            >
              {/* Image placeholder */}
              <motion.div
                whileHover={{ scale: 1.05 }}
                className="relative h-40 bg-gradient-to-br from-orange-500/20 to-amber-500/10 flex items-center justify-center overflow-hidden group-hover:from-orange-500/30 group-hover:to-amber-500/20 transition"
              >
                {rec.image_url ? (
                  <img
                    src={rec.image_url}
                    alt={rec.dish_name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="text-6xl">🍽️</div>
                )}
              </motion.div>

              {/* Content */}
              <div className="p-5 flex flex-col h-56">
                {/* Dish name and restaurant */}
                <div className="mb-4">
                  <h3 className="font-semibold text-base text-white truncate">
                    {rec.dish_name}
                  </h3>
                  <p className="text-sm text-zinc-400 truncate mt-2">
                    {rec.restaurant_name}
                  </p>
                </div>

                {/* Price and rating row */}
                <div className="flex items-center justify-between mb-4 text-base">
                  <span className="font-bold text-orange-400">
                    ₹{Number(rec.price || 0).toFixed(0)}
                  </span>
                  <motion.div
                    whileHover={{ scale: 1.1 }}
                    className="flex items-center gap-1 text-amber-300"
                  >
                    <Star size={16} fill="currentColor" />
                    <span className="font-semibold">{Number(rec.rating || 0).toFixed(1)}</span>
                  </motion.div>
                </div>

                {/* Reason */}
                <p className="text-sm text-zinc-400 leading-6 mb-5 flex-1 line-clamp-2">
                  {rec.reason || 'Recommended for you'}
                </p>

                {/* Add to cart button */}
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => onAddToCart?.(rec.dish_id)}
                  className="btn-primary w-full"
                >
                  Add to cart
                </motion.button>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  )
}
