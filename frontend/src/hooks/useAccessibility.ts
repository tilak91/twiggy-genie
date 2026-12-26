/**
 * useAccessibility Hook
 * Utilities for keyboard navigation and accessibility features
 */

import React, { useEffect, useRef, useCallback } from 'react'

/**
 * Hook to handle keyboard navigation with arrow keys
 * @param onArrowUp - Callback for up arrow
 * @param onArrowDown - Callback for down arrow
 * @param onArrowLeft - Callback for left arrow
 * @param onArrowRight - Callback for right arrow
 * @param enabled - Whether the hook is enabled
 */
export function useArrowKeyNavigation(
  onArrowUp?: () => void,
  onArrowDown?: () => void,
  onArrowLeft?: () => void,
  onArrowRight?: () => void,
  enabled = true
): void {
  useEffect(() => {
    if (!enabled) return

    const handleKeyDown = (event: KeyboardEvent) => {
      switch (event.key) {
        case 'ArrowUp':
          event.preventDefault()
          onArrowUp?.()
          break
        case 'ArrowDown':
          event.preventDefault()
          onArrowDown?.()
          break
        case 'ArrowLeft':
          event.preventDefault()
          onArrowLeft?.()
          break
        case 'ArrowRight':
          event.preventDefault()
          onArrowRight?.()
          break
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onArrowUp, onArrowDown, onArrowLeft, onArrowRight, enabled])
}

/**
 * Hook to handle Escape key
 * @param callback - Function to call when Escape is pressed
 * @param enabled - Whether the hook is enabled
 */
export function useEscapeKey(callback: () => void, enabled = true): void {
  useEffect(() => {
    if (!enabled) return

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        callback()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [callback, enabled])
}

/**
 * Hook to handle Enter key
 * @param callback - Function to call when Enter is pressed
 * @param enabled - Whether the hook is enabled
 */
export function useEnterKey(callback: () => void, enabled = true): void {
  useEffect(() => {
    if (!enabled) return

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Enter') {
        event.preventDefault()
        callback()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [callback, enabled])
}

/**
 * Hook to manage focus trap (keep focus within element)
 * @param ref - Ref to the element to trap focus in
 * @param enabled - Whether focus trap is enabled
 */
export function useFocusTrap(
  ref: React.RefObject<HTMLElement>,
  enabled = true
): void {
  useEffect(() => {
    if (!enabled || !ref.current) return

    const element = ref.current
    const focusableElements = element.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    )

    if (focusableElements.length === 0) return

    const firstElement = focusableElements[0] as HTMLElement
    const lastElement = focusableElements[focusableElements.length - 1] as HTMLElement

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Tab') return

      if (event.shiftKey) {
        if (document.activeElement === firstElement) {
          event.preventDefault()
          lastElement.focus()
        }
      } else {
        if (document.activeElement === lastElement) {
          event.preventDefault()
          firstElement.focus()
        }
      }
    }

    element.addEventListener('keydown', handleKeyDown)
    return () => element.removeEventListener('keydown', handleKeyDown)
  }, [ref, enabled])
}

/**
 * Hook to announce messages to screen readers
 * @returns Function to announce text
 */
export function useAnnounce() {
  const announcerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!announcerRef.current) {
      const announcer = document.createElement('div')
      announcer.setAttribute('aria-live', 'polite')
      announcer.setAttribute('aria-atomic', 'true')
      announcer.setAttribute('class', 'sr-only')
      document.body.appendChild(announcer)
      announcerRef.current = announcer
    }

    return () => {
      if (announcerRef.current) {
        announcerRef.current.remove()
      }
    }
  }, [])

  const announce = useCallback((message: string) => {
    if (announcerRef.current) {
      announcerRef.current.textContent = message
    }
  }, [])

  return announce
}

/**
 * Hook to skip to main content link
 * @returns Function to trigger skip link
 */
export function useSkipLink() {
  const handleSkipLink = useCallback(() => {
    const mainContent = document.querySelector('main')
    if (mainContent) {
      mainContent.focus()
      mainContent.scrollIntoView()
    }
  }, [])

  return handleSkipLink
}

/**
 * Hook to manage live region announcements for dynamic content
 * @returns Object with methods to announce different priority levels
 */
export function useLiveRegion() {
  const politeRef = useRef<HTMLDivElement | null>(null)
  const assertiveRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    // Create polite region
    if (!politeRef.current) {
      const polite = document.createElement('div')
      polite.setAttribute('aria-live', 'polite')
      polite.setAttribute('aria-atomic', 'true')
      polite.setAttribute('class', 'sr-only')
      document.body.appendChild(polite)
      politeRef.current = polite
    }

    // Create assertive region
    if (!assertiveRef.current) {
      const assertive = document.createElement('div')
      assertive.setAttribute('aria-live', 'assertive')
      assertive.setAttribute('aria-atomic', 'true')
      assertive.setAttribute('class', 'sr-only')
      document.body.appendChild(assertive)
      assertiveRef.current = assertive
    }

    return () => {
      if (politeRef.current) {
        politeRef.current.remove()
      }
      if (assertiveRef.current) {
        assertiveRef.current.remove()
      }
    }
  }, [])

  const announcePolite = useCallback((message: string) => {
    if (politeRef.current) {
      politeRef.current.textContent = message
    }
  }, [])

  const announceAssertive = useCallback((message: string) => {
    if (assertiveRef.current) {
      assertiveRef.current.textContent = message
    }
  }, [])

  return { announcePolite, announceAssertive }
}

/**
 * Hook to get keyboard shortcut handler
 * @param shortcuts - Object with shortcut key combinations and handlers
 * @param enabled - Whether shortcuts are enabled
 */
export function useKeyboardShortcuts(
  shortcuts: Record<string, () => void>,
  enabled = true
): void {
  useEffect(() => {
    if (!enabled) return

    const handleKeyDown = (event: KeyboardEvent) => {
      const key = `${event.ctrlKey || event.metaKey ? 'ctrl+' : ''}${event.shiftKey ? 'shift+' : ''}${event.key.toLowerCase()}`

      if (shortcuts[key]) {
        event.preventDefault()
        shortcuts[key]()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [shortcuts, enabled])
}

/**
 * Hook to detect if device has reduced motion preference
 * @returns true if user prefers reduced motion
 */
export function usePrefersReducedMotion(): boolean {
  const [prefersReducedMotion, setPrefersReducedMotion] = React.useState(false)

  React.useEffect(() => {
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
