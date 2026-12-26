
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import logging

from app.core.dependencies import get_current_user
from app.services.ai_agent import (
    call_mcp_tool,
    run_genie_agent,
)
from app.services.voice_service import transcribe_audio

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai", tags=["AI Agent"])

security = HTTPBearer()


# ==================================================
# REQUEST MODELS
# ==================================================

class AgentTestRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=500,
        description="Test message max 500 characters"
    )


class AgentChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=500,
        description="Chat message max 500 characters"
    )

    latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90,
        description="Latitude between -90 and 90"
    )

    longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180,
        description="Longitude between -180 and 180"
    )


# ==================================================
# LOCATION VALIDATION
# ==================================================

def validate_coordinates(
    latitude: float | None,
    longitude: float | None,
):
    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude are required.",
        )


# ==================================================
# MCP CONNECTION TEST
# ==================================================

@router.post("/test-mcp")
async def test_agent_mcp(
    request: AgentTestRequest,
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    result = await call_mcp_tool(
        token=credentials.credentials,
        tool_name="search_restaurants",
        arguments={"only_open": True},
    )

    return {
        "message": "AI to MCP connection successful",
        "user_city": current_user["city"],
        "mcp_result": result,
    }


# ==================================================
# TEXT CHAT
# ==================================================

@router.post("/chat")
async def chat_with_genie(
    request: AgentChatRequest,
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    validate_coordinates(
        request.latitude,
        request.longitude,
    )

    try:
        response = await run_genie_agent(
            token=credentials.credentials,
            user_message=request.message,
            user_latitude=request.latitude,
            user_longitude=request.longitude,
        )
    except Exception as error:
        logger.error(f"Unexpected error in /chat endpoint: {type(error).__name__}: {error}")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again.",
        )

    return {
        "success": True,
        "reply": response,
        "user_city": current_user["city"],
        "location_used": request.latitude is not None,
    }


# ==================================================
# VOICE CHAT
# ==================================================

@router.post("/voice")
async def voice_chat_with_genie(
    audio: UploadFile = File(...),
    latitude: float | None = Form(default=None, ge=-90, le=90),
    longitude: float | None = Form(default=None, ge=-180, le=180),
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    validate_coordinates(latitude, longitude)

    allowed_types = {
        "audio/webm",
        "audio/wav",
        "audio/x-wav",
        "audio/mpeg",
        "audio/mp4",
        "audio/ogg",
    }

    if audio.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format.",
        )

    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="No audio was received.",
        )

    if len(audio_bytes) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds the 15 MB limit.",
        )

    try:
        transcription = await transcribe_audio(
            audio_bytes=audio_bytes,
            mime_type=audio.content_type,
        )

        reply = await run_genie_agent(
            token=credentials.credentials,
            user_message=transcription,
            user_latitude=latitude,
            user_longitude=longitude,
        )

        return {
            "success": True,
            "transcription": transcription,
            "reply": reply,
            "user_city": current_user["city"],
            "location_used": latitude is not None,
        }

    except ValueError as error:
        logger.warning(f"Voice transcription validation error: {str(error)}")
        raise HTTPException(
            status_code=400,
            detail="Invalid voice input. Please try again.",
        )

    except NotImplementedError as error:
        logger.warning(f"Voice transcription unavailable: {str(error)}")
        raise HTTPException(
            status_code=501,
            detail="Voice transcription is not configured on the server.",
        )

    except Exception as error:
        print(
            f"[Voice API Error] "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Voice processing failed. Please try again.",
        )

    finally:
        await audio.close()
