import os
from app.services.ai_agent import groq_client

_MIME_TO_EXT = {
    "audio/webm": "webm",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/mpeg": "mp3",
    "audio/mp4": "m4a",
    "audio/ogg": "ogg",
}

WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo").strip()


async def transcribe_audio(
    audio_bytes: bytes,
    mime_type: str,
) -> str:
    """
    Transcribe uploaded audio bytes to text using Groq Whisper API.
    """
    if not audio_bytes:
        raise ValueError("Audio payload is empty.")

    ext = _MIME_TO_EXT.get((mime_type or "").lower(), "webm")
    filename = f"voice.{ext}"

    response = await groq_client.audio.transcriptions.create(
        file=(filename, audio_bytes, mime_type or "audio/webm"),
        model=WHISPER_MODEL,
        response_format="text",
    )

    text = response.strip() if isinstance(response, str) else str(getattr(response, "text", "")).strip()
    if not text:
        raise ValueError("No speech could be transcribed from the audio.")

    return text
