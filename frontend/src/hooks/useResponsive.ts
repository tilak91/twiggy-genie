/**
 * useResponsive Hook
 * Utilities for responsive design and breakpoint detection
 */

import { useState, useEffect } from 'react'

type Breakpoint = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl'

const breakpoints: Record<Breakpoint, number> = {
  xs: 375,
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
}

/**
 * Hook to detect if window matches a specific breakpoint
 * @param breakpoint - Breakpoint name
 * @returns true if window width >= breakpoint
 */
export function useIsBreakpoint(breakpoint: Breakpoint): boolean {
  const [isBreakpoint, setIsBreakpoint] = useState(false)

  useEffect(() => {
    const checkBreakpoint = () => {
      setIsBreakpoint(window.innerWidth >= breakpoints[breakpoint])
    }

    checkBreakpoint()
    window.addEventListener('resize', checkBreakpoint)
    return () => window.removeEventListener('resize', checkBreakpoint)
  }, [breakpoint])

  return isBreakpoint
}

/**
 * Hook to get current breakpoint
 * @returns Current breakpoint name
 */
export function useCurrentBreakpoint(): Breakpoint {
  const [current, setCurrent] = useState<Breakpoint>('xs')

  useEffect(() => {
    const checkBreakpoint = () => {
      const width = window.innerWidth

      if (width >= breakpoints['2xl']) {
        setCurrent('2xl')
      } else if (width >= breakpoints.xl) {
        setCurrent('xl')
      } else if (width >= breakpoints.lg) {
        setCurrent('lg')
      } else if (width >= breakpoints.md) {
        setCurrent('md')
      } else if (width >= breakpoints.sm) {
        setCurrent('sm')
      } else {
        setCurrent('xs')
      }
    }

    checkBreakpoint()
    window.addEventListener('resize', checkBreakpoint)
    return () => window.removeEventListener('resize', checkBreakpoint)
  }, [])

  return current
}

/**
 * Hook to check if device is mobile
 * @returns true if window width < md breakpoint
 */
export function useMobile(): boolean {
  return !useIsBreakpoint('md')
}

/**
 * Hook to check if device is tablet or desktop
 * @returns true if window width >= md breakpoint
 */
export function useDesktopOrTablet(): boolean {
  return useIsBreakpoint('md')
}

/**
 * Hook to check if device is desktop
 * @returns true if window width >= lg breakpoint
 */
export function useDesktop(): boolean {
  return useIsBreakpoint('lg')
}

/**
 * Hook to get device orientation
 * @returns 'portrait' or 'landscape'
 */
export function useOrientation(): 'portrait' | 'landscape' {
  const [orientation, setOrientation] = useState<'portrait' | 'landscape'>(
    window.innerHeight > window.innerWidth ? 'portrait' : 'landscape'
  )

  useEffect(() => {
    const handleOrientationChange = () => {
      const isPortrait = window.innerHeight > window.innerWidth
      setOrientation(isPortrait ? 'portrait' : 'landscape')
    }

    window.addEventListener('resize', handleOrientationChange)
    return () => window.removeEventListener('resize', handleOrientationChange)
  }, [])

  return orientation
}

/**
 * Hook to detect if device has touch support
 * @returns true if device supports touch
 */
export function useTouch(): boolean {
  const [hasTouch, setHasTouch] = useState(false)

  useEffect(() => {
    const hasTouch =
      'ontouchstart' in window ||
      navigator.maxTouchPoints > 0 ||
      (navigator as any).msMaxTouchPoints > 0

    setHasTouch(hasTouch)
  }, [])

  return hasTouch
}

/**
 * Hook to detect preferred color scheme
 * @returns 'light' or 'dark'
 */
export function usePreferredColorScheme(): 'light' | 'dark' {
  const [scheme, setScheme] = useState<'light' | 'dark'>('dark')

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: light)')
    setScheme(mediaQuery.matches ? 'light' : 'dark')

    const handleChange = (e: MediaQueryListEvent) => {
      setScheme(e.matches ? 'light' : 'dark')
    }

    mediaQuery.addEventListener('change', handleChange)
    return () => mediaQuery.removeEventListener('change', handleChange)
  }, [])

  return scheme
}

/**
 * Hook to detect if system prefers reduced motion
 * @returns true if user prefers reduced motion
 */
export function usePrefersReducedMotion(): boolean {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false)

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
    setPrefersReducedMotion(mediaQuery.matches)

    const handleChange = (e: MediaQueryListEvent) => {
      setPrefersReducedMotion(e.matches)
    }

    mediaQuery.addEventListener('change', handleChange)
    return () => mediaQuery.removeEventListener('change', handleChange)
  }, [])

  return prefersReducedMotion
}

/**
 * Hook to get viewport dimensions
 * @returns Object with width and height
 */
export function useViewport(): { width: number; height: number } {
  const [viewport, setViewport] = useState({
    width: typeof window !== 'undefined' ? window.innerWidth : 0,
    height: typeof window !== 'undefined' ? window.innerHeight : 0,
  })

  useEffect(() => {
    const handleResize = () => {
      setViewport({
        width: window.innerWidth,
        height: window.innerHeight,
      })
    }

    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [])

  return viewport
}
