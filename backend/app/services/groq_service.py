"""
Groq LLM Service Layer

Provides a unified interface for Groq API interactions, replacing Gemini.
Supports:
- Chat completions
- Conversation history
- Tool/function calling
- Streaming responses
- Error handling and rate-limit management
- Safe logging without credential exposure
"""

import os
import json
import logging
from pathlib import Path
from typing import Any, Optional
from dotenv import load_dotenv
from groq import Groq

logger = logging.getLogger(__name__)

# ==================================================
# CONFIGURATION
# ==================================================

BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=BACKEND_ENV, override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

if not GROQ_API_KEY:
    raise RuntimeError(
        f"GROQ_API_KEY is missing from {BACKEND_ENV}. "
        "Please set a valid Groq API key to use the Groq LLM provider."
    )

# Initialize Groq client
groq_client = Groq(api_key=GROQ_API_KEY)

logger.info(f"Groq LLM service initialized with model: {GROQ_MODEL}")


# ==================================================
# RESPONSE TYPES
# ==================================================

class GroqResponse:
    """Unified response object for Groq API calls."""
    
    def __init__(
        self,
        content: str,
        tool_calls: Optional[list[dict[str, Any]]] = None,
        finish_reason: str = "stop",
        usage: Optional[dict[str, int]] = None,
    ):
        self.content = content
        self.tool_calls = tool_calls or []
        self.finish_reason = finish_reason
        self.usage = usage or {}
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary format."""
        return {
            "content": self.content,
            "tool_calls": self.tool_calls,
            "finish_reason": self.finish_reason,
            "usage": self.usage,
        }


# ==================================================
# CHAT COMPLETION INTERFACE
# ==================================================

def create_chat_completion(
    messages: list[dict[str, str]],
    tools: Optional[list[dict[str, Any]]] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    timeout: float = 30.0,
) -> GroqResponse:
    """
    Create a chat completion using Groq API.
    
    Args:
        messages: List of message dicts with 'role' and 'content'
        tools: Optional list of tool definitions (function schemas)
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate
        timeout: Request timeout in seconds
    
    Returns:
        GroqResponse with content and optional tool calls
    
    Raises:
        RuntimeError: If API key is missing or request fails
    """
    
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY not configured. "
            "Cannot make LLM requests without valid API key."
        )
    
    try:
        # Prepare request parameters
        request_kwargs = {
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        # Add tools if provided (for tool calling)
        if tools:
            request_kwargs["tools"] = [
                {
                    "type": "function",
                    "function": tool,
                }
                for tool in tools
            ]
        
        # Make the API call
        response = groq_client.chat.completions.create(
            **request_kwargs,
            timeout=timeout,
        )
        
        # Parse response
        message = response.choices[0].message
        content = message.content or ""
        
        # Handle tool calls
        tool_calls = []
        if hasattr(message, "tool_calls") and message.tool_calls:
            for tool_call in message.tool_calls:
                tool_calls.append({
                    "id": tool_call.id,
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                })
        
        # Build response
        return GroqResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason=response.choices[0].finish_reason or "stop",
            usage={
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            },
        )
    
    except Exception as error:
        logger.error(f"Groq API error: {type(error).__name__}")
        raise


async def create_chat_completion_async(
    messages: list[dict[str, Any]],
    tools: Optional[list[dict[str, Any]]] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    timeout: float = 30.0,
) -> GroqResponse:
    """
    Async wrapper for chat completion using a worker thread so the event loop is not blocked.
    """
    import asyncio

    return await asyncio.to_thread(
        create_chat_completion,
        messages=messages,
        tools=tools,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout,
    )


# ==================================================
# STREAMING INTERFACE
# ==================================================

def stream_chat_completion(
    messages: list[dict[str, str]],
    tools: Optional[list[dict[str, Any]]] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    timeout: float = 30.0,
):
    """
    Stream chat completion responses from Groq API.
    
    Yields partial content chunks as they arrive.
    
    Args:
        messages: List of message dicts
        tools: Optional tool definitions
        temperature: Sampling temperature
        max_tokens: Maximum tokens
        timeout: Request timeout
    
    Yields:
        Dict chunks with content updates
    """
    
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY not configured.")
    
    try:
        # Prepare request parameters
        request_kwargs = {
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        
        # Add tools if provided
        if tools:
            request_kwargs["tools"] = [
                {
                    "type": "function",
                    "function": tool,
                }
                for tool in tools
            ]
        
        # Stream the response
        with groq_client.chat.completions.create(
            **request_kwargs,
            timeout=timeout,
        ) as stream:
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield {
                        "type": "content_block_delta",
                        "content_block": {
                            "type": "text",
                            "text": chunk.choices[0].delta.content,
                        },
                    }
    
    except Exception as error:
        logger.error(f"Groq streaming error: {type(error).__name__}")
        raise


# ==================================================
# MESSAGE FORMATTING HELPERS
# ==================================================

def format_system_message(system_prompt: str) -> dict[str, str]:
    """Format a system message."""
    return {
        "role": "system",
        "content": system_prompt,
    }


def format_user_message(content: str) -> dict[str, str]:
    """Format a user message."""
    return {
        "role": "user",
        "content": content,
    }


def format_assistant_message(content: str) -> dict[str, str]:
    """Format an assistant message."""
    return {
        "role": "assistant",
        "content": content,
    }


def format_tool_result_message(tool_call_id: str, result: str) -> dict[str, Any]:
    """Format a tool result message in OpenAI-compatible Groq format."""
    if not isinstance(tool_call_id, str) or not tool_call_id.strip():
        raise ValueError("tool_call_id must be a non-empty string")
    return {
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": result if isinstance(result, str) else json.dumps(result, default=str),
    }


# ==================================================
# CONVERSATION MANAGEMENT
# ==================================================

def build_conversation_messages(
    system_prompt: str,
    conversation_history: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build an OpenAI/Groq-compatible conversation message list from history.
    Ensures every role='tool' message has a valid matching tool_call_id.
    """
    messages: list[dict[str, Any]] = [format_system_message(system_prompt)]
    pending_tool_call_ids: set[str] = set()

    for msg in conversation_history:
        role = msg.get("role")
        if role == "user":
            pending_tool_call_ids.clear()
            messages.append(format_user_message(msg.get("content", "")))
        elif role == "assistant":
            pending_tool_call_ids.clear()
            assistant_msg: dict[str, Any] = {
                "role": "assistant",
                "content": msg.get("content", "") if msg.get("content") is not None else "",
            }
            tool_calls = msg.get("tool_calls")
            if isinstance(tool_calls, list) and tool_calls:
                assistant_msg["tool_calls"] = tool_calls
                pending_tool_call_ids = {
                    tc["id"] for tc in tool_calls if isinstance(tc, dict) and tc.get("id")
                }
            messages.append(assistant_msg)
        elif role == "tool":
            tool_call_id = msg.get("tool_call_id")
            if isinstance(tool_call_id, str) and tool_call_id.strip() and tool_call_id in pending_tool_call_ids:
                messages.append(format_tool_result_message(tool_call_id, msg.get("content", "")))
            else:
                logger.warning("Skipping tool message without matching tool_call_id")

    return messages


# ==================================================
# TOOL CALLING HELPERS
# ==================================================

def parse_tool_calls(response: GroqResponse) -> list[dict[str, Any]]:
    """
    Parse tool calls from Groq response.
    
    Returns:
        List of tool call objects with name and arguments
    """
    tool_calls = []
    
    for tool_call in response.tool_calls:
        try:
            # Parse arguments if they're a JSON string
            args = tool_call["function"]["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            
            tool_calls.append({
                "id": tool_call.get("id", ""),
                "name": tool_call["function"]["name"],
                "arguments": args,
            })
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse tool call: {e}")
    
    return tool_calls


# ==================================================
# ERROR HANDLING
# ==================================================

def is_rate_limit_error(error: Exception) -> bool:
    """Check if error is a rate limit error."""
    error_str = str(error).lower()
    return any(phrase in error_str for phrase in [
        "rate limit",
        "429",
        "too many requests",
    ])


def is_auth_error(error: Exception) -> bool:
    """Check if error is an authentication error."""
    error_str = str(error).lower()
    return any(phrase in error_str for phrase in [
        "unauthorized",
        "401",
        "authentication",
        "invalid api key",
    ])


# ==================================================
# CONFIGURATION VALIDATION
# ==================================================

def validate_configuration() -> bool:
    """
    Validate Groq configuration at startup.
    
    Returns:
        True if valid, raises exception if not
    """
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY environment variable is not set. "
            "Please configure it in backend/.env"
        )
    
    if not GROQ_MODEL:
        raise RuntimeError(
            "GROQ_MODEL environment variable is not set. "
            "Using default: openai/gpt-oss-120b"
        )
    
    logger.info(
        f"Groq configuration validated. "
        f"Model: {GROQ_MODEL[:30]}..."
    )
    
    return True


# Validate on import
try:
    validate_configuration()
except RuntimeError as e:
    logger.error(f"Groq configuration error: {e}")
    # Don't raise here - allow module to load, error will occur at request time
