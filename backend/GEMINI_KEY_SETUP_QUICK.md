# Quick Setup: Gemini API Key

## Problem
Backend returns `401 UNAUTHENTICATED` when calling Gemini API.

## Cause
`backend/.env` contains a placeholder API key (not a real one from Google).

## Fix (3 Steps)

### 1. Get Your Real API Key
Go to: https://makersuite.google.com/app/apikey
- Click "Create API Key"
- Copy the generated key (it's safe to share on your local machine only)

### 2. Update backend/.env
Replace this line:
```
GEMINI_API_KEY=AQ.newKeyRotated_8xL4vR6tW1sY3aZ5bC9dE0fG1hJ2kM3nO5pQ7rS9tU1vW3
```

With your real key:
```
GEMINI_API_KEY=AIzaSyDxyz...your-key...
```

**Important**: 
- Don't add quotes around the key
- No extra spaces before/after the value
- Keep this file private (it's in .gitignore)

### 3. Restart Backend
```bash
cd backend
python -m uvicorn app.main:app --reload
```

## Test It
Send a message to `/api/ai/chat` endpoint. It should work now.

## Still Getting 401?
- Double-check the key is copied exactly with no spaces
- Verify the key hasn't been revoked in Google AI Studio
- Make sure you got the key from "API Key" section, not "OAuth" or "Service Account"

## Need Help?
See `GEMINI_SETUP.md` for detailed troubleshooting.
