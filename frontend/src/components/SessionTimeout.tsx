import { useEffect, useState } from 'react'
import { AlertCircle, LogOut } from 'lucide-react'
import AuthService from '../services/authService'

interface SessionTimeoutProps {
  onLogout: () => void
  warningThresholdMinutes?: number
}

/**
 * Component to monitor session timeout and warn user
 * Shows warning when token is expiring soon
 */
export function SessionTimeout({
  onLogout,
  warningThresholdMinutes = 5,
}: SessionTimeoutProps) {
  const [showWarning, setShowWarning] = useState(false)
  const [timeRemaining, setTimeRemaining] = useState<string | null>(null)

  useEffect(() => {
    if (!AuthService.isAuthenticated()) {
      return
    }

    // Check token expiry every 10 seconds
    const interval = setInterval(() => {
      if (AuthService.isTokenExpiringSoon()) {
        setShowWarning(true)

        // Calculate time remaining
        try {
          const expiry = sessionStorage.getItem('twiggy_genie_token_expiry')
          if (expiry) {
            const timeLeft = parseInt(expiry, 10) - Date.now()
            const minutes = Math.floor(timeLeft / 60000)
            const seconds = Math.floor((timeLeft % 60000) / 1000)
            setTimeRemaining(`${minutes}:${seconds.toString().padStart(2, '0')}`)
          }
        } catch {
          // Silently fail
        }
      } else if (showWarning) {
        setShowWarning(false)
        setTimeRemaining(null)
      }

      // Check if token is expired
      if (!AuthService.isAuthenticated()) {
        setShowWarning(false)
        onLogout()
      }
    }, 10000)

    return () => clearInterval(interval)
  }, [onLogout, showWarning])

  if (!showWarning) {
    return null
  }

  return (
    <div
      role="alert"
      className="fixed bottom-4 right-4 z-50 flex items-center gap-3 rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-200"
    >
      <AlertCircle size={18} className="shrink-0" />

      <div className="flex-1">
        <p className="font-medium">Session expiring soon</p>
        <p className="text-xs text-amber-100/70 mt-1">
          {timeRemaining} remaining • Start a new chat to stay connected
        </p>
      </div>

      <button
        onClick={() => {
          AuthService.clearToken()
          onLogout()
        }}
        className="shrink-0 flex items-center gap-1 rounded-md bg-amber-500/20 px-3 py-1.5 text-xs font-medium text-amber-200 hover:bg-amber-500/30 transition"
      >
        <LogOut size={14} />
        Exit
      </button>
    </div>
  )
}
