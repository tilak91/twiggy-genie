#!/usr/bin/env python3
"""
Test script to verify which GEMINI_API_KEY is being loaded.
This script does NOT print the key - only verifies load source and status.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Simulate the exact loading that ai_agent.py does
# ai_agent.py is at: backend/app/services/ai_agent.py
# It does: Path(__file__).resolve().parents[2] / ".env"
# Which means 2 parents up from services/ = backend/
BACKEND_ENV = Path(__file__).resolve().parents[0] / ".env"

print(f"Looking for .env at: {BACKEND_ENV}")
print(f"File exists: {BACKEND_ENV.exists()}")

if BACKEND_ENV.exists():
    load_dotenv(dotenv_path=BACKEND_ENV, override=True)
    
    key = os.getenv("GEMINI_API_KEY", "").strip()
    
    if not key:
        print("❌ GEMINI_API_KEY is EMPTY")
    elif len(key) < 20:
        print(f"⚠️ GEMINI_API_KEY is suspiciously short: {len(key)} chars")
        # Check if it's the placeholder
        if "newKeyRotated" in key or "AQ." in key:
            print("   ^ This looks like the PLACEHOLDER key (not a real Gemini key)")
    else:
        print(f"✅ GEMINI_API_KEY loaded: {len(key)} characters")
        print(f"   Starts with: {key[:10]}...")
        print(f"   Ends with: ...{key[-10:]}")
        
        # Check format
        if key.startswith("AQ.") or "newKeyRotated" in key:
            print("   ⚠️ Format suggests PLACEHOLDER (not real Google key)")
        elif key.startswith("AIza"):
            print("   ✅ Format looks like valid Google API key (AIza prefix)")
        else:
            print(f"   ? Format: Starts with {key[:5]}")
else:
    print(f"❌ .env file NOT FOUND at {BACKEND_ENV}")

print("\nChecking Windows environment variables...")
win_key = os.environ.get("GEMINI_API_KEY", "")
if win_key:
    print(f"⚠️ Windows env var GEMINI_API_KEY is set: {len(win_key)} chars")
else:
    print("✅ Windows env var GEMINI_API_KEY is NOT set (good - use .env file)")
