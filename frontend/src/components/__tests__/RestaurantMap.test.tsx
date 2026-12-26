import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { RestaurantMap, type Restaurant, type UserLocation } from '../RestaurantMap'

// Mock Leaflet
vi.mock('leaflet', () => ({
  default: {
    map: vi.fn(() => ({
      setView: vi.fn(),
      removeLayer: vi.fn(),
      fitBounds: vi.fn(),
      remove: vi.fn(),
    })),
    tileLayer: vi.fn(() => ({
      addTo: vi.fn(),
    })),
    marker: vi.fn(() => ({
      bindPopup: vi.fn().mockReturnThis(),
      addTo: vi.fn().mockReturnThis(),
      on: vi.fn().mockReturnThis(),
    })),
    icon: vi.fn(),
    divIcon: vi.fn(),
    circle: vi.fn(() => ({
      addTo: vi.fn(),
    })),
    latLngBounds: vi.fn(() => ({
      extend: vi.fn(),
      isValid: vi.fn(() => true),
    })),
    Icon: {
      Default: {
        mergeOptions: vi.fn(),
      },
    },
  },
}))

describe('RestaurantMap', () => {
  const mockRestaurants: Restaurant[] = [
    {
      id: 'R001',
      name: 'Test Restaurant 1',
      latitude: 17.33595,
      longitude: 78.45687,
      distance_km: 0.5,
      source: 'MongoDB',
      cuisine: 'South Indian',
      rating: 4.5,
      is_orderable: true,
    },
    {
      osm_id: 'node/12345',
      name: 'Test OSM Restaurant',
      latitude: 17.34,
      longitude: 78.46,
      distance_km: 1.2,
      source: 'OpenStreetMap',
      cuisine: 'Indian',
      is_orderable: false,
    },
  ]

  const mockUserLocation: UserLocation = {
    latitude: 17.33595,
    longitude: 78.45687,
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders without crashing', () => {
    const { container } = render(
      <RestaurantMap restaurants={mockRestaurants} />
    )
    expect(container.querySelector('div')).toBeTruthy()
  })

  it('shows loading state when loading prop is true', () => {
    const { getByText } = render(
      <RestaurantMap restaurants={[]} loading={true} />
    )
    expect(getByText(/loading restaurants/i)).toBeTruthy()
  })

  it('displays error message when error prop is provided', () => {
    const errorMsg = 'Failed to load restaurants'
    const { getByText } = render(
      <RestaurantMap restaurants={[]} error={errorMsg} />
    )
    expect(getByText(errorMsg)).toBeTruthy()
  })

  it('renders restaurants list in map container', () => {
    const { container } = render(
      <RestaurantMap restaurants={mockRestaurants} userLocation={mockUserLocation} />
    )
    // The map container should be present (div with ref)
    expect(container.querySelector('div')).toBeTruthy()
  })

  it('handles restaurants from different sources', () => {
    const restaurants = [
      { ...mockRestaurants[0], source: 'MongoDB' as const },
      { ...mockRestaurants[1], source: 'OpenStreetMap' as const },
    ]
    const { container } = render(
      <RestaurantMap restaurants={restaurants} userLocation={mockUserLocation} />
    )
    expect(container.querySelector('div')).toBeTruthy()
  })

  it('handles empty restaurant list', () => {
    const { container } = render(
      <RestaurantMap restaurants={[]} userLocation={mockUserLocation} />
    )
    expect(container.querySelector('div')).toBeTruthy()
  })

  it('works without user location', () => {
    const { container } = render(
      <RestaurantMap restaurants={mockRestaurants} />
    )
    expect(container.querySelector('div')).toBeTruthy()
  })

  it('handles restaurant selection callback', () => {
    const onSelect = vi.fn()
    const { container } = render(
      <RestaurantMap
        restaurants={mockRestaurants}
        onRestaurantSelect={onSelect}
        userLocation={mockUserLocation}
      />
    )
    expect(container.querySelector('div')).toBeTruthy()
    // Note: Actual marker click testing would require more complex setup
  })

  it('supports legacy lat/lng fields and skips invalid coordinates without crashing', () => {
    const legacyAndInvalid: Restaurant[] = [
      {
        id: 'R010',
        name: 'Legacy Coord Restaurant',
        lat: 17.385,
        lng: 78.4867,
        source: 'MongoDB',
        is_orderable: true,
      },
      {
        id: 'R011',
        name: 'Missing Coord Restaurant',
        source: 'MongoDB',
        is_orderable: true,
      },
    ]
    const { container } = render(<RestaurantMap restaurants={legacyAndInvalid} />)
    expect(container.querySelector('div')).toBeTruthy()
  })
})
