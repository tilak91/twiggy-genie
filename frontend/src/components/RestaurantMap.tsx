import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { AlertCircle } from 'lucide-react'

type MapStyleKey = 'osm' | 'streets' | 'satellite'

const TILE_LAYERS: Record<
  MapStyleKey,
  { label: string; url: string; attribution: string; maxZoom: number; subdomains?: string }
> = {
  osm: {
    label: 'OpenStreetMap',
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  },
  streets: {
    label: 'Streets',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri &mdash; OpenStreetMap contributors',
    maxZoom: 19,
  },
  satellite: {
    label: 'Satellite',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri',
    maxZoom: 19,
  },
}

export interface Restaurant {
  id?: string
  restaurant_id?: string
  osm_id?: string
  name: string
  latitude?: number
  longitude?: number
  lat?: number
  lng?: number
  distance_km?: number
  source: 'MongoDB' | 'OpenStreetMap'
  cuisine?: string
  rating?: number
  is_orderable: boolean
  phone?: string
  website?: string
  price_band?: number
  open_hours?: string
  opening_hours?: string
}

function resolveCoordinates(restaurant: Restaurant): [number, number] | null {
  const lat = Number(restaurant.latitude ?? restaurant.lat)
  const lng = Number(restaurant.longitude ?? restaurant.lng)
  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lng) ||
    lat < -90 ||
    lat > 90 ||
    lng < -180 ||
    lng > 180
  ) {
    return null
  }
  return [lat, lng]
}

export interface UserLocation {
  latitude: number
  longitude: number
}

interface RestaurantMapProps {
  restaurants: Restaurant[]
  userLocation?: UserLocation | null
  onRestaurantSelect?: (restaurant: Restaurant) => void
  loading?: boolean
  error?: string | null
}

// Fix default icon issue with Leaflet (guarded for test mocks)
if (L.Icon?.Default?.mergeOptions) {
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  })
}

function escapeHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function safeHttpUrl(url?: string): string | null {
  if (!url) return null
  const trimmed = url.trim()
  if (/^https?:\/\//i.test(trimmed)) return trimmed
  return null
}

export const RestaurantMap: React.FC<RestaurantMapProps> = ({
  restaurants,
  userLocation,
  onRestaurantSelect,
  loading = false,
  error = null,
}) => {
  const mapContainer = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const tileLayerRef = useRef<L.TileLayer | null>(null)
  const markers = useRef<L.Marker[]>([])
  const userMarker = useRef<L.Marker | null>(null)
  const userCircle = useRef<L.Circle | null>(null)
  const [mapStyle, setMapStyle] = useState<MapStyleKey>('osm')

  // Initialize map once — container stays mounted so Leaflet never loses its DOM node
  useEffect(() => {
    if (!mapContainer.current || map.current) return

    const defaultLocation: [number, number] = userLocation
      ? [userLocation.latitude, userLocation.longitude]
      : [17.385, 78.4867]

    map.current = L.map(mapContainer.current, {
      zoomControl: true,
      preferCanvas: true,
    }).setView(defaultLocation, 12)

    const initialStyle = TILE_LAYERS.osm
    tileLayerRef.current = L.tileLayer(initialStyle.url, {
      attribution: initialStyle.attribution,
      maxZoom: initialStyle.maxZoom,
      ...(initialStyle.subdomains ? { subdomains: initialStyle.subdomains } : {}),
    }).addTo(map.current)

    // Force Leaflet to recalculate container dimensions after layout/animation
    const timers = [100, 400].map((delay) =>
      window.setTimeout(() => {
        map.current?.invalidateSize?.()
      }, delay)
    )

    let resizeObserver: ResizeObserver | null = null
    if (typeof ResizeObserver !== 'undefined' && mapContainer.current) {
      resizeObserver = new ResizeObserver(() => {
        map.current?.invalidateSize?.()
      })
      resizeObserver.observe(mapContainer.current)
    }

    return () => {
      timers.forEach((id) => window.clearTimeout(id))
      resizeObserver?.disconnect()
      if (map.current) {
        map.current.remove()
        map.current = null
        tileLayerRef.current = null
      }
    }
  }, [])

  // Swap basemap tiles when user switches Streets / Dark / Satellite
  useEffect(() => {
    if (!map.current) return
    if (tileLayerRef.current) {
      map.current.removeLayer(tileLayerRef.current)
    }
    const style = TILE_LAYERS[mapStyle]
    tileLayerRef.current = L.tileLayer(style.url, {
      attribution: style.attribution,
      maxZoom: style.maxZoom,
      ...(style.subdomains ? { subdomains: style.subdomains } : {}),
    }).addTo(map.current)
  }, [mapStyle])

  // Update map with restaurants
  useEffect(() => {
    if (!map.current) return

    // Clear existing markers
    markers.current.forEach((marker) => {
      map.current?.removeLayer(marker)
    })
    markers.current = []

    if (restaurants.length === 0) return

    // Create marker group for bounds fitting
    const bounds = L.latLngBounds([])

    restaurants.forEach((restaurant) => {
      const coords = resolveCoordinates(restaurant)
      if (!coords) {
        return
      }
      const [lat, lng] = coords

      const isOrderable = restaurant.is_orderable
      const isMongoDB = restaurant.source === 'MongoDB'

      // Sleek, uncluttered markers: prominent glowing emerald pins for orderable MongoDB
      // restaurants on top, compact crisp blue dots for OSM discovery locations underneath.
      const icon = isOrderable
        ? L.divIcon({
            className: 'custom-marker',
            html: `
              <div style="
                background: linear-gradient(135deg, #10b981, #059669);
                width: 28px;
                height: 28px;
                border-radius: 50%;
                border: 2.5px solid #ffffff;
                box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.28), 0 4px 10px rgba(0, 0, 0, 0.45);
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 13px;
              ">
                🍽️
              </div>
            `,
            iconSize: [28, 28],
            iconAnchor: [14, 14],
            popupAnchor: [0, -16],
          })
        : L.divIcon({
            className: 'custom-marker',
            html: `
              <div style="
                background-color: ${isMongoDB ? '#10b981' : '#3b82f6'};
                width: 12px;
                height: 12px;
                border-radius: 50%;
                border: 2px solid rgba(255, 255, 255, 0.92);
                box-shadow: 0 1px 4px rgba(0, 0, 0, 0.4);
                opacity: 0.9;
              "></div>
            `,
            iconSize: [12, 12],
            iconAnchor: [6, 6],
            popupAnchor: [0, -8],
          })

      const marker = L.marker([lat, lng], {
        icon,
        title: restaurant.name,
        zIndexOffset: isOrderable ? 1000 : isMongoDB ? 500 : 0,
      })

      // Create sanitized popup content (treat OSM/DB text as untrusted data)
      const safeName = escapeHtml(restaurant.name)
      const safeCuisine = restaurant.cuisine ? escapeHtml(restaurant.cuisine) : ''
      const safeHours = restaurant.open_hours || restaurant.opening_hours
        ? escapeHtml(restaurant.open_hours || restaurant.opening_hours)
        : ''
      const safePhone = restaurant.phone ? escapeHtml(restaurant.phone) : ''
      const safeWebsite = safeHttpUrl(restaurant.website)
      const popupBtnId = `map-popup-btn-${escapeHtml(restaurant.id || restaurant.osm_id || restaurant.name).replace(/[^a-zA-Z0-9_-]/g, '_')}`

      const popupContent = `
        <div style="max-width: 280px; font-family: system-ui, -apple-system;">
          <div style="margin-bottom: 8px;">
            <div style="font-weight: bold; font-size: 14px; color: #1f2937;">
              ${safeName}
            </div>
            <div style="font-size: 12px; color: #6b7280; margin-top: 4px;">
              <span style="
                display: inline-block;
                background-color: ${isMongoDB ? '#d1fae5' : '#dbeafe'};
                color: ${isMongoDB ? '#065f46' : '#0c4a6e'};
                padding: 2px 8px;
                border-radius: 12px;
                margin-right: 4px;
              ">
                ${isMongoDB ? 'MongoDB' : 'OSM'}
              </span>
              ${
                isOrderable
                  ? `<span style="display: inline-block; background-color: #fef3c7; color: #92400e; padding: 2px 8px; border-radius: 12px;">Orderable</span>`
                  : ''
              }
            </div>
          </div>

          ${
            restaurant.distance_km !== undefined
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 4px;">
                   📍 ${Number(restaurant.distance_km).toFixed(1)} km away
                 </div>`
              : ''
          }

          ${
            safeCuisine
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 4px;">
                   🍜 ${safeCuisine}
                 </div>`
              : ''
          }

          ${
            restaurant.rating
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 4px;">
                   ⭐ ${escapeHtml(restaurant.rating)}
                 </div>`
              : ''
          }

          ${
            safeHours
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 8px;">
                   🕐 ${safeHours}
                 </div>`
              : ''
          }

          ${
            safePhone
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 4px;">
                   📞 <a href="tel:${safePhone}" style="color: #2563eb;">${safePhone}</a>
                 </div>`
              : ''
          }

          ${
            safeWebsite
              ? `<div style="font-size: 12px; color: #374151; margin-bottom: 8px;">
                   🌐 <a href="${escapeHtml(safeWebsite)}" target="_blank" rel="noopener noreferrer" style="color: #2563eb;">View Website</a>
                 </div>`
              : ''
          }

          <button id="${popupBtnId}" type="button" style="
            width: 100%;
            padding: 6px;
            background-color: #f97316;
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            margin-top: 8px;
          ">
            ${isOrderable ? 'View Menu' : 'View Details'}
          </button>
        </div>
      `

      marker.bindPopup(popupContent, { maxWidth: 280 })

      marker.on('popupopen', () => {
        const btn = document.getElementById(popupBtnId)
        if (btn && onRestaurantSelect) {
          btn.onclick = () => onRestaurantSelect(restaurant)
        }
      })

      marker.on('click', () => {
        if (onRestaurantSelect) {
          onRestaurantSelect(restaurant)
        }
      })

      marker.addTo(map.current!)
      markers.current.push(marker)
      bounds.extend([lat, lng])
    })

    // Add user location if available
    if (userLocation) {
      if (userMarker.current) {
        map.current.removeLayer(userMarker.current)
      }
      if (userCircle.current) {
        map.current.removeLayer(userCircle.current)
      }

      userMarker.current = L.marker([userLocation.latitude, userLocation.longitude], {
        icon: L.divIcon({
          className: 'user-location-marker',
          html: `
            <div style="
              width: 16px;
              height: 16px;
              border-radius: 50%;
              background-color: #0ea5e9;
              border: 3px solid #ffffff;
              box-shadow: 0 0 0 6px rgba(14, 165, 233, 0.3), 0 2px 6px rgba(0, 0, 0, 0.35);
            "></div>
          `,
          iconSize: [16, 16],
          iconAnchor: [8, 8],
        }),
        title: 'Your Location',
        zIndexOffset: 2000,
      })
        .bindPopup('📍 Your Location')
        .addTo(map.current)

      // Add accuracy circle (500m)
      userCircle.current = L.circle([userLocation.latitude, userLocation.longitude], {
        radius: 500,
        color: '#3b82f6',
        fill: false,
        weight: 2,
        opacity: 0.5,
        dashArray: '5, 5',
      }).addTo(map.current)

      bounds.extend([userLocation.latitude, userLocation.longitude])
    }

    // Fit map to bounds & refresh layout
    if (bounds.isValid()) {
      map.current.fitBounds(bounds, { padding: [50, 50], maxZoom: 15 })
    }
    map.current.invalidateSize?.()
  }, [restaurants, userLocation, onRestaurantSelect])

  return (
    <div className="relative w-full h-full min-h-[420px] rounded-2xl overflow-hidden border border-white/10 shadow-2xl bg-[#18181b]">
      {/* Always-mounted Leaflet container so map tiles stay visible across loading updates */}
      <div ref={mapContainer} className="w-full h-full min-h-[420px]" />

      {/* Map style switcher (Streets / Dark / Satellite) */}
      <div className="absolute top-3 right-3 z-[500] flex items-center gap-1 rounded-xl border border-white/15 bg-[#09090b]/85 p-1 backdrop-blur-md shadow-lg">
        {(Object.keys(TILE_LAYERS) as MapStyleKey[]).map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setMapStyle(key)}
            className={`px-2.5 py-1 rounded-lg text-xs font-medium transition ${
              mapStyle === key
                ? 'bg-orange-500 text-white shadow'
                : 'text-zinc-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            {TILE_LAYERS[key].label}
          </button>
        ))}
      </div>

      {/* Compact legend */}
      <div className="absolute bottom-4 left-3 z-[500] flex items-center gap-3 rounded-xl border border-white/15 bg-[#09090b]/85 px-3 py-2 text-xs text-zinc-200 backdrop-blur-md shadow-lg">
        <span className="flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-emerald-500 ring-2 ring-white/80" />
          Orderable
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-blue-500 ring-1 ring-white/80" />
          OSM Discovery
        </span>
        {userLocation && (
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-sky-400 ring-2 ring-sky-400/40" />
            You
          </span>
        )}
      </div>

      {/* Loading overlay (does NOT unmount the map) */}
      {loading && (
        <div className="absolute inset-0 z-[600] flex items-center justify-center bg-black/45 backdrop-blur-[2px]">
          <div className="flex items-center gap-3 rounded-xl border border-white/15 bg-[#141418]/95 px-5 py-3 shadow-xl">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-orange-500 border-t-transparent" />
            <p className="text-sm font-medium text-white">Loading restaurants...</p>
          </div>
        </div>
      )}

      {/* Error overlay */}
      {error && (
        <div className="absolute inset-0 z-[600] flex items-center justify-center bg-black/65 backdrop-blur-sm">
          <div className="text-center px-6 py-4 rounded-xl border border-red-500/30 bg-[#181214]">
            <AlertCircle className="w-10 h-10 text-red-400 mx-auto mb-2" />
            <p className="text-sm text-red-200 font-medium">{error}</p>
          </div>
        </div>
      )}
    </div>
  )
}
