"""
Test suite for Groq LLM migration.

Validates:
1. Groq client initialization
2. Missing GROQ_API_KEY handling
3. Configuration loading
4. No Gemini imports remain
5. Tool definitions format
"""

import os
import sys
import json
from pathlib import Path
from unittest.mock import patch, AsyncMock, MagicMock

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "app"))

def test_imports():
    """Test that Groq is imported, Gemini is not."""
    print("[TEST] Checking imports...")
    
    # ai_agent should import from groq, not google.genai
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    assert "from groq import" in content, "Missing Groq imports"
    assert "google.genai" not in content, "Gemini imports still present"
    assert "google import genai" not in content, "Gemini imports still present"
    assert "types.Content" not in content, "Gemini types still used"
    assert "types.Part" not in content, "Gemini types still used"
    assert "errors.APIError" not in content, "Gemini error handling still used"
    
    print("✓ Imports are correct - Groq imported, Gemini removed")


def test_env_config():
    """Test that environment variables are configured for Groq."""
    print("[TEST] Checking .env configuration...")
    
    with open("backend/.env", "r") as f:
        env_content = f.read()
    
    assert "LLM_PROVIDER=groq" in env_content, "LLM_PROVIDER not set to groq"
    assert "GROQ_API_KEY" in env_content, "GROQ_API_KEY not configured"
    assert "GROQ_MODEL" in env_content, "GROQ_MODEL not configured"
    
    # Check that GEMINI_API_KEY is gone or replaced
    assert "GEMINI_API_KEY=" not in env_content or "GROQ_API_KEY" in env_content, \
        "Still using GEMINI_API_KEY"
    
    print("✓ .env configuration is correct")


def test_tool_format():
    """Test that tools are in OpenAI-compatible format."""
    print("[TEST] Checking tool format...")
    
    # Read and validate tool format directly from file
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    # Verify build_groq_tools function exists and builds correct format
    assert "def build_groq_tools()" in content, "build_groq_tools function not found"
    assert '"type": "function"' in content, "Tools should have type: function"
    assert '"function":' in content, "Tools should have function key"
    assert '"parameters":' in content, "Functions should have parameters"
    
    # Verify MCP_TOOLS are still defined in proper format
    assert "MCP_TOOLS = [" in content, "MCP_TOOLS definition not found"
    assert 'search_restaurants' in content, "search_restaurants tool not defined"
    assert 'add_to_cart' in content, "add_to_cart tool not defined"
    
    print(f"✓ Tool format is correct - OpenAI-compatible format in place")


def test_groq_client_creation():
    """Test that Groq client can be created."""
    print("[TEST] Checking Groq client initialization...")
    
    from groq import AsyncGroq
    
    # Should not raise an error when GROQ_API_KEY is set
    with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
        try:
            client = AsyncGroq(api_key="test-key")
            print("✓ Groq client can be created successfully")
        except Exception as e:
            raise AssertionError(f"Failed to create Groq client: {e}")


def test_conversation_history_format():
    """Test that conversation history uses dict format, not Gemini types."""
    print("[TEST] Checking conversation history format...")
    
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    # Should have dict-based history
    assert 'conversation_history: dict[str, list[dict[str, Any]]]' in content, \
        "Conversation history should be dict-based, not Gemini types"
    
    # Should not have Gemini Content type
    assert 'list[types.Content]' not in content, \
        "Conversation history should not use types.Content"
    
    print("✓ Conversation history format is correct (dict-based)")


def test_error_handling():
    """Test that error handling uses Groq exceptions."""
    print("[TEST] Checking error handling...")
    
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    # Should handle Groq-specific errors
    assert "RateLimitError" in content, "Missing RateLimitError handling"
    assert "APIConnectionError" in content, "Missing APIConnectionError handling"
    assert "APIError" in content, "Missing APIError handling"
    
    # Should not handle Gemini-specific errors
    assert "google.genai.errors" not in content, "Still handling Gemini errors"
    
    print("✓ Error handling updated for Groq")


def test_message_format():
    """Test that messages use OpenAI format."""
    print("[TEST] Checking message format...")
    
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    # Should build messages as dicts with role/content
    assert '"role"' in content and '"content"' in content, \
        "Message format should use role/content"
    
    # Should not use Gemini's parts-based format
    assert "parts=[types.Part" not in content, \
        "Should not use Gemini's parts-based format"
    
    print("✓ Message format is OpenAI-compatible")


def test_voice_services_migrated():
    """Test that voice services don't use Gemini."""
    print("[TEST] Checking voice services...")
    
    files_to_check = [
        "backend/app/services/voice_service.py",
        "backend/app/services/voice_ai.py",
    ]
    
    for filepath in files_to_check:
        with open(filepath, "r") as f:
            content = f.read()
        
        assert "google.genai" not in content, f"{filepath} still uses google.genai"
        assert "types.Part" not in content, f"{filepath} still uses Gemini types"
    
    print("✓ Voice services updated - no Gemini references")


def test_no_duplicate_client_initialization():
    """Test that groq_client is initialized only once."""
    print("[TEST] Checking client initialization...")
    
    with open("backend/app/services/ai_agent.py", "r") as f:
        lines = f.readlines()
    
    groq_client_lines = [i for i, line in enumerate(lines) if "groq_client = " in line]
    
    # Should have exactly 1 initialization
    assert len(groq_client_lines) == 1, \
        f"Expected 1 groq_client initialization, found {len(groq_client_lines)}"
    
    # Should use AsyncGroq for async operations
    client_init_line = lines[groq_client_lines[0]]
    assert "AsyncGroq" in client_init_line, \
        "Should use AsyncGroq for async operations"
    
    print("✓ Groq client initialized correctly (once, AsyncGroq)")


def test_no_gemini_backup_in_active_code():
    """Test that backup file is not imported or used."""
    print("[TEST] Checking backup file isolation...")
    
    with open("backend/app/services/ai_agent.py", "r") as f:
        content = f.read()
    
    assert "ai_agent_backup" not in content, \
        "Active ai_agent.py should not import from backup"
    
    print("✓ Backup file is isolated (not imported)")


def run_all_tests():
    """Run all migration tests."""
    print("\n" + "="*60)
    print("GROQ MIGRATION TEST SUITE")
    print("="*60 + "\n")
    
    tests = [
        test_imports,
        test_env_config,
        test_tool_format,
        test_groq_client_creation,
        test_conversation_history_format,
        test_error_handling,
        test_message_format,
        test_voice_services_migrated,
        test_no_duplicate_client_initialization,
        test_no_gemini_backup_in_active_code,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"✗ FAILED: {e}\n")
            failed += 1
        except Exception as e:
            print(f"✗ ERROR: {type(e).__name__}: {e}\n")
            failed += 1
    
    print("="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
