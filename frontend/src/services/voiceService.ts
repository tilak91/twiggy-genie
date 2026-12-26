// @ts-nocheck
/**
 * Voice Service: Speech-to-Text and Text-to-Speech integration
 */

type SpeechRecognitionEvent = Event & {
  results: SpeechRecognitionResultList;
  error?: string;
};

interface VoiceServiceConfig {
  apiBaseUrl: string;
  token: string;
  language?: string;
}

export interface VoiceResult {
  transcript: string;
  isFinal: boolean;
  confidence: number;
}

class VoiceService {
  private recognition: SpeechRecognition | null = null;
  private synthesis: SpeechSynthesisUtterance | null = null;
  private config: VoiceServiceConfig;
  private isListening: boolean = false;
  private listeners: {
    onStart?: () => void;
    onResult?: (result: VoiceResult) => void;
    onError?: (error: string) => void;
    onEnd?: () => void;
    onSpeakStart?: () => void;
    onSpeakEnd?: () => void;
  } = {};

  constructor(config: VoiceServiceConfig) {
    this.config = config;
    this.initializeSpeechRecognition();
  }

  private initializeSpeechRecognition(): void {
    // Check browser support
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
      console.warn("Speech Recognition API not supported in this browser");
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = false;
    this.recognition.interimResults = true;
    this.recognition.language = this.config.language || "en-IN";

    // Event handlers
    this.recognition.onstart = () => {
      this.isListening = true;
      this.listeners.onStart?.();
    };

    this.recognition.onresult = (event: any) => {
      let interimTranscript = "";
      let isFinal = false;
      let confidence = 0;

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        confidence = event.results[i][0].confidence;

        if (event.results[i].isFinal) {
          isFinal = true;
        } else {
          interimTranscript += transcript;
        }
      }

      this.listeners.onResult?.({
        transcript: event.results[event.results.length - 1][0].transcript,
        isFinal,
        confidence,
      });
    };

    this.recognition.onerror = (event: any) => {
      const errorMessage = `Speech recognition error: ${event.error}`;
      console.error(errorMessage);
      this.listeners.onError?.(errorMessage);
    };

    this.recognition.onend = () => {
      this.isListening = false;
      this.listeners.onEnd?.();
    };
  }

  /**
   * Start listening for voice input
   */
  startListening(): void {
    if (!this.recognition) {
      this.listeners.onError?.("Speech Recognition not supported");
      return;
    }

    try {
      this.recognition.start();
    } catch (error) {
      // Already listening
      console.debug("Already listening");
    }
  }

  /**
   * Stop listening
   */
  stopListening(): void {
    if (!this.recognition) return;
    this.recognition.stop();
  }

  /**
   * Abort listening
   */
  abort(): void {
    if (!this.recognition) return;
    this.recognition.abort();
  }

  /**
   * Check if currently listening
   */
  getIsListening(): boolean {
    return this.isListening;
  }

  /**
   * Register event listeners
   */
  on(
    event: keyof typeof this.listeners,
    callback: (...args: any[]) => void
  ): void {
    this.listeners[event as keyof typeof this.listeners] = callback as any;
  }

  /**
   * Speak text using Web Speech API
   */
  async speak(text: string, language: string = "en-IN"): Promise<void> {
    return new Promise((resolve, reject) => {
      // Cancel any ongoing speech
      window.speechSynthesis.cancel();

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = language;
      utterance.rate = 1;
      utterance.pitch = 1;
      utterance.volume = 1;

      utterance.onstart = () => {
        this.listeners.onSpeakStart?.();
      };

      utterance.onend = () => {
        this.listeners.onSpeakEnd?.();
        resolve();
      };

      utterance.onerror = (error: any) => {
        reject(new Error(`Speech synthesis error: ${error.error}`));
      };

      window.speechSynthesis.speak(utterance);
    });
  }

  /**
   * Stop speaking
   */
  stopSpeaking(): void {
    window.speechSynthesis.cancel();
  }

  /**
   * Check if browser supports voice features
   */
  static isSupported(): {
    stt: boolean;
    tts: boolean;
  } {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const SpeechSynthesis = window.speechSynthesis;

    return {
      stt: !!SpeechRecognition,
      tts: !!SpeechSynthesis,
    };
  }

  /**
   * Request microphone permission
   */
  static async requestMicrophonePermission(): Promise<boolean> {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      return true;
    } catch (error) {
      console.error("Microphone permission denied:", error);
      return false;
    }
  }

  /**
   * Get available voices
   */
  static getAvailableVoices(): SpeechSynthesisVoice[] {
    return window.speechSynthesis.getVoices();
  }
}

export default VoiceService;
