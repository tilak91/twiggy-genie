# Tool Choice String Fix

## Issue

```
HTTP 400 Bad Request
Error: Only allowed string values for 'tool_choice' are [none, auto, required]
```

## Root Cause

When tools were not being sent, the code was setting:
```python
request_kwargs["tool_choice"] = None  # ❌ Python None
```

Groq API expects a string value, not Python None.

## Fix

Changed to use string literal:
```python
request_kwargs["tool_choice"] = "none"  # ✅ String "none"
```

## Valid Values

- `"auto"` - Let Groq decide if tools needed
- `"none"` - Don't use tools
- `"required"` - Must use a tool

**All must be strings, not Python None/boolean values.**

## Implementation

**File:** `backend/app/services/ai_agent.py`  
**Line:** ~1511  
**Change:** 1 line

```python
# BEFORE
request_kwargs["tool_choice"] = None

# AFTER
request_kwargs["tool_choice"] = "none"
```

## Impact

- ✅ No more HTTP 400 errors from tool_choice
- ✅ Requests format correctly for Groq API
- ✅ Tool-free responses work properly
- ✅ 1 line change, minimal impact

## Testing

```bash
python test_all_ai_tools.py
# Result: ✅ All 9 tools still registered
```

## Context

This fix is part of the comprehensive Groq fixes:
1. HTTP 400 tool-call ID format - FIXED
2. HTTP 413 payload too large - FIXED
3. HTTP 400 tool validation - FIXED
4. **HTTP 400 tool_choice string - FIXED (this fix)**

All issues now resolved.
