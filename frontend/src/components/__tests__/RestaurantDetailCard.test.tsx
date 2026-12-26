import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { RestaurantDetailCard } from '../RestaurantDetailCard'
import type { Restaurant } from '../RestaurantMap'

describe('RestaurantDetailCard', () => {
  const mockMongoDBRestaurant: Restaurant = {
    id: 'R001',
    name: 'Chaat Hub',
    latitude: 17.33595,
    longitude: 78.45687,
    distance_km: 0.5,
    source: 'MongoDB',
    cuisine: 'South Indian',
    rating: 4.5,
    is_orderable: true,
    price_band: 2,
    open_hours: '10:00-23:00',
    phone: '+91-40-12345678',
    website: 'https://chaathub.com',
  }

  const mockOSMRestaurant: Restaurant = {
    osm_id: 'node/12345',
    name: 'Local Eatery',
    latitude: 17.34,
    longitude: 78.46,
    distance_km: 1.2,
    source: 'OpenStreetMap',
    is_orderable: false,
  }

  it('renders MongoDB restaurant with all details', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(screen.getByText('Chaat Hub')).toBeTruthy()
    expect(screen.getAllByText(/MongoDB/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/Orderable/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText(/4.5/)).toBeTruthy()
    expect(screen.getByText(/0.5 km/)).toBeTruthy()
  })

  it('displays source badge (MongoDB vs OSM)', () => {
    const { getAllByText, rerender } = render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(getAllByText(/MongoDB/).length).toBeGreaterThanOrEqual(1)
    
    rerender(
      <RestaurantDetailCard restaurant={mockOSMRestaurant} />
    )
    
    expect(getAllByText(/OpenStreetMap/).length).toBeGreaterThanOrEqual(1)
  })

  it('shows orderability badge for orderable restaurants', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(screen.getAllByText(/✓ Orderable/).length).toBeGreaterThanOrEqual(1)
  })

  it('shows discovery-only badge for OSM restaurants without menu', () => {
    render(
      <RestaurantDetailCard restaurant={mockOSMRestaurant} />
    )
    
    expect(screen.getByText(/Discovery Only/)).toBeTruthy()
  })

  it('displays contact information', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(screen.getByText('+91-40-12345678')).toBeTruthy()
    expect(screen.getByText('10:00-23:00')).toBeTruthy()
  })

  it('displays price band for available restaurants', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(screen.getByText(/₹₹/)).toBeTruthy()
  })

  it('calls onViewMenu when View Menu button clicked', () => {
    const onViewMenu = vi.fn()
    render(
      <RestaurantDetailCard
        restaurant={mockMongoDBRestaurant}
        onViewMenu={onViewMenu}
      />
    )
    
    const viewMenuButton = screen.getByText(/View Menu/)
    fireEvent.click(viewMenuButton)
    
    expect(onViewMenu).toHaveBeenCalled()
  })

  it('calls onAddToCart when Add to Cart button clicked', () => {
    const onAddToCart = vi.fn()
    render(
      <RestaurantDetailCard
        restaurant={mockMongoDBRestaurant}
        onAddToCart={onAddToCart}
      />
    )
    
    const addToCartButton = screen.getByText(/Add to Cart/)
    fireEvent.click(addToCartButton)
    
    expect(onAddToCart).toHaveBeenCalled()
  })

  it('disables Add to Cart button for non-orderable restaurants', () => {
    render(
      <RestaurantDetailCard restaurant={mockOSMRestaurant} />
    )
    
    const addToCartButton = screen.queryByText(/Add to Cart/)
    // For non-orderable, button should be disabled or not present
    expect(addToCartButton === null || addToCartButton?.hasAttribute('disabled')).toBeTruthy()
  })

  it('calls onClose when close button clicked', () => {
    const onClose = vi.fn()
    render(
      <RestaurantDetailCard
        restaurant={mockMongoDBRestaurant}
        onClose={onClose}
      />
    )
    
    const closeButton = screen.getByRole('button', { name: /close/i })
    fireEvent.click(closeButton)
    
    expect(onClose).toHaveBeenCalled()
  })

  it('displays source information legend', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    expect(screen.getByText(/Source Information/)).toBeTruthy()
    expect(screen.getAllByText(/MongoDB/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/OpenStreetMap/).length).toBeGreaterThanOrEqual(1)
  })

  it('shows warning for OSM-only restaurants', () => {
    render(
      <RestaurantDetailCard restaurant={mockOSMRestaurant} />
    )
    
    expect(screen.getByText(/OSM discovery/i)).toBeTruthy()
    expect(screen.getByText(/information may be incomplete/i)).toBeTruthy()
  })

  it('renders website link when provided', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    const websiteLink = screen.getByText(/chaathub\.com/i)
    const link = websiteLink.closest('a') as HTMLAnchorElement
    expect(link).toBeTruthy()
    expect(link.href).toContain('https://chaathub.com')
    expect(link.target).toBe('_blank')
  })

  it('renders phone link when provided', () => {
    render(
      <RestaurantDetailCard restaurant={mockMongoDBRestaurant} />
    )
    
    const phoneLink = screen.getByText('+91-40-12345678')
    const link = phoneLink.closest('a') as HTMLAnchorElement
    expect(link).toBeTruthy()
    expect(link.href).toBe('tel:+91-40-12345678')
  })
})
