/**
 * VoiceInput Component - Speech-to-Text interface with animated feedback
 */

import React, { useEffect, useState, useRef } from "react"
import { Mic, Loader } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"
import VoiceService from "../services/voiceService"

interface VoiceInputProps {
  onTranscript: (text: string) => void
  onError?: (error: string) => void
  isEnabled?: boolean
  language?: string
}

export const VoiceInput: React.FC<VoiceInputProps> = ({
  onTranscript,
  onError,
  isEnabled = true,
  language = "en-IN",
}) => {
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [transcript, setTranscript] = useState("")
  const [interimTranscript, setInterimTranscript] = useState("")
  const [permissionGranted, setPermissionGranted] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const voiceServiceRef = useRef<VoiceService | null>(null)
  const transcriptRef = useRef("")
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animationFrameRef = useRef<number | null>(null)

  // Check browser support
  useEffect(() => {
    const support = VoiceService.isSupported()
    if (!support.stt) {
      setError("Speech Recognition not supported in this browser")
    }
  }, [])

  // Initialize voice service
  useEffect(() => {
    if (!isEnabled || VoiceService.isSupported().stt === false) return

    const service = new VoiceService({
      apiBaseUrl: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
      token: "",
      language,
    })

    service.on("onStart", () => {
      setIsListening(true)
      transcriptRef.current = ""
      setTranscript("")
      setInterimTranscript("")
      drawWaveform()
    })

    service.on("onResult", (result) => {
      if (result.isFinal) {
        transcriptRef.current = result.transcript
        setTranscript(result.transcript)
        setInterimTranscript("")
      } else {
        setInterimTranscript(result.transcript)
      }
    })

    service.on("onError", (error) => {
      setError(error)
      setIsListening(false)
      onError?.(error)
    })

    service.on("onEnd", () => {
      setIsListening(false)
      if (transcriptRef.current) {
        onTranscript(transcriptRef.current)
      }
    })

    service.on("onSpeakStart", () => {
      setIsSpeaking(true)
    })

    service.on("onSpeakEnd", () => {
      setIsSpeaking(false)
    })

    voiceServiceRef.current = service

    return () => {
      voiceServiceRef.current?.abort()
    }
  }, [isEnabled, language, onTranscript, onError])

  // Animated waveform drawing
  const drawWaveform = () => {
    if (!canvasRef.current || !isListening) return

    const canvas = canvasRef.current
    const ctx = canvas.getContext("2d")
    if (!ctx) return

    // Clear canvas with gradient
    ctx.fillStyle = "#ffffff"
    ctx.fillRect(0, 0, canvas.width, canvas.height)

    // Draw waveform with animation
    const barCount = 40
    const barWidth = canvas.width / barCount
    const centerY = canvas.height / 2

    ctx.fillStyle = "#f97316"
    for (let i = 0; i < barCount; i++) {
      const height =
        Math.sin((i + Date.now() / 100) * 0.1) * (centerY * 0.6) + centerY * 0.4
      ctx.fillRect(i * barWidth + 2, centerY - height / 2, barWidth - 4, height)
    }

    animationFrameRef.current = requestAnimationFrame(drawWaveform)
  }

  const handleMicClick = async () => {
    if (isListening) {
      voiceServiceRef.current?.stopListening()
      setIsListening(false)
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
      return
    }

    // Request permission if needed
    if (!permissionGranted) {
      try {
        const hasPermission = await VoiceService.requestMicrophonePermission()
        if (!hasPermission) {
          setError("Microphone permission denied")
          onError?.("Microphone permission denied")
          return
        }
        setPermissionGranted(true)
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : "Permission error"
        setError(errorMsg)
        onError?.(errorMsg)
        return
      }
    }

    setError(null)
    voiceServiceRef.current?.startListening()
  }

  const handleSpeak = async (text: string) => {
    if (!text) return
    try {
      await voiceServiceRef.current?.speak(text, language)
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Speech error"
      setError(errorMsg)
      onError?.(errorMsg)
    }
  }

  if (error && !isListening) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-center p-4 bg-red-500/10 rounded-lg border border-red-500/20"
      >
        <p className="text-base text-red-300">{error}</p>
      </motion.div>
    )
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Microphone button */}
      <motion.button
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        onClick={handleMicClick}
        disabled={!isEnabled}
        className={`btn-primary flex items-center justify-center gap-3 py-4 text-base ${
          isListening
            ? "!bg-gradient-to-r !from-red-500 !to-red-600 animate-pulse shadow-lg shadow-red-600/20"
            : isSpeaking
              ? "!bg-gradient-to-r !from-purple-500 !to-purple-600 shadow-lg shadow-purple-600/20"
              : ""
        }`}
      >
        {isListening ? (
          <>
            <motion.div animate={{ rotate: 360 }} transition={{ duration: 2, repeat: Infinity }}>
              <Loader className="w-6 h-6" />
            </motion.div>
            Listening...
          </>
        ) : isSpeaking ? (
          <>
            <motion.div animate={{ rotate: 360 }} transition={{ duration: 2, repeat: Infinity }}>
              <Loader className="w-6 h-6" />
            </motion.div>
            Speaking...
          </>
        ) : (
          <>
            <Mic className="w-6 h-6" />
            Tap to Speak
          </>
        )}
      </motion.button>

      {/* Waveform display */}
      <AnimatePresence>
        {isListening && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
          >
            <canvas
              ref={canvasRef}
              width={300}
              height={100}
              className="w-full border border-orange-500/30 rounded-lg bg-white/[0.03]"
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Transcript display */}
      <AnimatePresence>
        {(transcript || interimTranscript) && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="p-4 bg-orange-500/10 rounded-lg border border-orange-500/20"
          >
            <p className="text-base text-zinc-300">
              {transcript}
              {interimTranscript && (
                <span className="text-zinc-500 italic"> {interimTranscript}</span>
              )}
            </p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Status indicator */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="flex items-center gap-3 text-sm text-zinc-500"
      >
        <motion.div
          animate={{ scale: [1, 1.2, 1] }}
          transition={{ duration: 2, repeat: Infinity }}
          className={`h-3 w-3 rounded-full ${
            isListening ? "bg-red-500" : isSpeaking ? "bg-purple-500" : "bg-zinc-600"
          }`}
        />
        {isListening ? "Listening..." : isSpeaking ? "Speaking..." : "Ready"}
      </motion.div>
    </div>
  )
}

export default VoiceInput
