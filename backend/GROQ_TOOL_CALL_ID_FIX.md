# Groq Tool-Call ID Fix

## Problem

The Twiggy Genie backend was failing when using tools with Groq's LLM API. The error was:

```
HTTP 400: 'role:tool' messages.3.tool_call_id property 'tool_call_id' is missing
```

This occurred when processing tool responses in the conversation history.

## Root Cause

The original code appended tool results as a **single** `role="tool"` message with all results nested inside the JSON content:

```python
# OLD BROKEN CODE
messages_for_groq.append({
    "role": "tool",
    "content": json.dumps(tool_results_for_groq),  # ✗ WRONG
})
# where tool_results_for_groq = [
#   {"tool_call_id": "call_111", "result": "..."},
#   {"tool_call_id": "call_222", "result": "..."},
# ]
```

**Why this failed:**
- Groq's OpenAI-compatible API requires `tool_call_id` **at the message level**, not nested in content
- Each tool response must be in its own message
- The API validates that every `role="tool"` message has a top-level `tool_call_id` field

## Solution

Changed the code to append **individual** `role="tool"` messages for each tool result, with `tool_call_id` at the message level:

```python
# NEW FIXED CODE
for tool_result in tool_results_for_groq:
    messages_for_groq.append({
        "role": "tool",
        "tool_call_id": tool_result["tool_call_id"],  # ✓ At message level
        "content": tool_result["result"],
    })
```

## Message Format Comparison

### Before (Broken)
```json
{
  "role": "tool",
  "content": "[{\"tool_call_id\": \"call_111\", \"result\": \"...\"}, {\"tool_call_id\": \"call_222\", \"result\": \"...\"}]"
}
```
❌ Groq API error: `tool_call_id property missing`

### After (Fixed)
```json
{
  "role": "tool",
  "tool_call_id": "call_111",
  "content": "..."
}
```
```json
{
  "role": "tool",
  "tool_call_id": "call_222",
  "content": "..."
}
```
✅ Groq API validation passes

## Full Conversation Flow (Fixed)

1. **User sends message**
   ```
   "Find vegetarian restaurants near me"
   ```

2. **Groq returns tool call request**
   ```json
   {
     "role": "assistant",
     "content": null,
     "tool_calls": [
       {
         "id": "call_12345",
         "type": "function",
         "function": {
           "name": "search_restaurants",
           "arguments": "{\"query\": \"vegetarian\", ...}"
         }
       }
     ]
   }
   ```

3. **Backend appends assistant message to history**
   - Stores the assistant message with tool_calls array

4. **Backend executes tool** (search_restaurants)
   - Calls MCP tool
   - Gets result
   - **Preserves tool_call_id: "call_12345"**

5. **Backend appends tool response message**
   ```json
   {
     "role": "tool",
     "tool_call_id": "call_12345",
     "content": "UNTRUSTED TOOL DATA BEGIN\n{...restaurant results...}\nUNTRUSTED TOOL DATA END"
   }
   ```

6. **Sends updated conversation to Groq**
   - Groq receives assistant message + tool response message
   - Validates tool_call_id matches
   - Processes results

7. **Groq returns final response**
   ```json
   {
     "role": "assistant",
     "content": "I found some great vegetarian restaurants for you: ...",
     "tool_calls": null
   }
   ```

8. **User sees final response**

## Implementation Details

**File Modified:** `backend/app/services/ai_agent.py`

**Function:** `run_genie_agent()` (line ~1274)

**Changed Code Section:** Lines ~1610-1620

**Key Points:**
- Tool call ID is extracted: `tool_id = tool_call.id`
- Tool result is wrapped with same ID: `{"tool_call_id": tool_id, "result": tool_content}`
- Each tool result appended as separate message
- Message structure matches OpenAI format: `{"role": "tool", "tool_call_id": id, "content": str}`

## Testing

Run the message format tests to verify the fix:

```bash
python test_groq_tool_message_fix.py
```

Expected output:
```
✓ Tool messages have tool_call_id at message level
✓ Multiple tool calls get individual messages
✓ Tool IDs match between assistant and tool messages
✓ Format is OpenAI-compatible for Groq API
```

## Verification

The fix was verified with:

1. **Structural Tests** (test_groq_tool_message_fix.py)
   - Message format structure
   - Multiple tool handling
   - Tool ID matching
   - Comparison with old broken format

2. **Existing Test Suite**
   - MCP tools registration: ✓ All 9 tools functional
   - Tool execution paths: ✓ No regression

3. **End-to-End Scenario** (manual testing recommended)
   - Input: "Find vegetarian restaurants near me"
   - Expected: Tool search → AI response with recommendations
   - Verification: No HTTP 400 errors

## Related Changes

This fix is part of the Groq migration from Gemini. No other changes needed to:
- MCP tool execution (`call_mcp_tool()`)
- Web search (`search_web_service()`)
- Error handling
- Conversation history storage
- Frontend implementation
- Database schema
- Authentication

## OpenAI API Compatibility

The fixed format is fully compatible with:
- OpenAI API specification
- Groq's OpenAI-compatible endpoints
- Future LLM migrations that support this standard

The key requirement is:
- `role="tool"` messages MUST have top-level `tool_call_id` field
- Each tool response gets its own message
- `tool_call_id` values must match corresponding `assistant` message `tool_calls[*].id`
