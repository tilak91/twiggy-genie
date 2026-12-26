#!/usr/bin/env python3
"""
Test to identify the exact Gemini API authentication issue.
Focus: api_key vs credentials vs enterprise/vertexai flags.
"""

import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Load .env
BACKEND_ENV = Path(__file__).resolve().parents[0] / ".env"
load_dotenv(dotenv_path=BACKEND_ENV, override=True)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

print("=" * 70)
print("GEMINI API AUTHENTICATION TEST")
print("=" * 70)

print(f"\n1. Configuration Check:")
print(f"   GEMINI_API_KEY present: {'Yes' if GEMINI_API_KEY else 'No'}")
print(f"   GEMINI_API_KEY format: {GEMINI_API_KEY[:10]}..." if GEMINI_API_KEY else "   N/A")

if not GEMINI_API_KEY:
    print("\n❌ GEMINI_API_KEY is empty - cannot proceed")
    exit(1)

print(f"\n2. Creating Gemini Client (like ai_agent.py does)...")
try:
    from google import genai
    
    # This is exactly how ai_agent.py creates the client
    gemini_client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options={"timeout": 30000},
    )
    print(f"   ✅ Client created successfully")
    
    # Check what mode the client is in
    print(f"\n3. Client Configuration Analysis:")
    print(f"   Client type: {type(gemini_client)}")
    
    # Check if it's using enterprise/vertexai
    if hasattr(gemini_client, '_api_client'):
        api_client = gemini_client._api_client
        print(f"   API client type: {type(api_client)}")
        
        # Try to find out which authentication method is being used
        print(f"\n4. Authentication Method Check:")
        
        # Check for credentials attribute
        if hasattr(api_client, '_credentials'):
            print(f"   Has _credentials attribute")
            creds = api_client._credentials
            print(f"   Credentials type: {type(creds)}")
            if creds:
                print(f"   Credentials: {creds}")
        
        # Check for api_key
        if hasattr(api_client, '_api_key'):
            print(f"   Has _api_key attribute")
        
        # Check for http_client
        if hasattr(api_client, '_http_client'):
            print(f"   HTTP client type: {type(api_client._http_client)}")
        
        # Try to find authentication headers
        print(f"\n5. Request Headers Analysis:")
        print(f"   Attempting to inspect headers...")
        
        # Look at the base URL to understand mode
        if hasattr(api_client, '_base_url') or hasattr(api_client, 'base_url'):
            base_url_attr = getattr(api_client, '_base_url', None) or getattr(api_client, 'base_url', None)
            print(f"   Base URL: {base_url_attr}")
            if 'vertex' in str(base_url_attr).lower():
                print(f"   ⚠️  Using Vertex AI endpoint (enterprise mode)")
            elif 'generativelanguage' in str(base_url_attr).lower():
                print(f"   ✅ Using Gemini Developer API endpoint")
            else:
                print(f"   ? Base URL: {base_url_attr}")
    
except Exception as e:
    print(f"   ❌ Error creating client: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print(f"\n6. Model Configuration:")
MODEL_NAME = "gemini-3.5-flash-lite"
print(f"   Configured model: {MODEL_NAME}")
print(f"   Model supported by Gemini Developer API: Yes")

print(f"\n7. Attempting Test Request (Async)...")
try:
    async def test_request():
        try:
            # This is the same call that ai_agent.py makes
            response = await gemini_client.aio.models.generate_content(
                model=MODEL_NAME,
                contents="Hello, Gemini",
            )
            print(f"   ✅ Request successful!")
            print(f"   Response: {response}")
            return True
        except Exception as e:
            print(f"   ❌ Request failed")
            print(f"   Error type: {type(e).__name__}")
            print(f"   Error message: {str(e)}")
            
            # Try to extract more details
            if hasattr(e, 'code'):
                print(f"   Error code: {e.code}")
            if hasattr(e, 'status_code'):
                print(f"   HTTP status: {e.status_code}")
            if hasattr(e, 'args'):
                print(f"   Error args: {e.args}")
            
            return False
    
    success = asyncio.run(test_request())
    
    if not success:
        print(f"\n8. Diagnostic Suggestions:")
        print(f"   - Check if API key is valid (from Google AI Studio)")
        print(f"   - Check if API key has permissions for Gemini Developer API")
        print(f"   - Verify API key is not an OAuth token or Vertex AI credential")
        print(f"   - Check access_token_type error specifically")
    
except Exception as e:
    print(f"   ❌ Error in test: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
