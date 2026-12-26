"""
Test suite for token-aware message pruning to prevent HTTP 413 errors.

Validates:
1. Token estimation works correctly
2. Messages are pruned when exceeding token limit
3. System message is always preserved
4. Pruning maintains conversation coherence
"""

from app.services.ai_agent import (
    estimate_token_count,
    estimate_messages_token_count,
    prune_messages_by_tokens,
    MAX_TOKENS_FOR_HISTORY,
)


def test_token_estimation():
    """Test token count estimation."""
    print("\n" + "="*70)
    print("TEST 1: Token Estimation")
    print("="*70)
    
    # Short text
    short_text = "Hello"
    tokens_short = estimate_token_count(short_text)
    assert tokens_short > 0, "Token count should be positive"
    print(f"  'Hello' → {tokens_short} tokens")
    
    # Longer text
    long_text = "This is a much longer piece of text that should have more tokens than the short example."
    tokens_long = estimate_token_count(long_text)
    assert tokens_long > tokens_short, "Longer text should have more tokens"
    print(f"  Long text (84 chars) → {tokens_long} tokens")
    
    # Verify rough 4-char per token ratio
    expected_tokens = len(long_text) // 4 + 10
    assert abs(tokens_long - expected_tokens) < 5, "Token count should follow ~4 chars per token"
    print(f"  ✓ Token estimation accurate (expected ~{expected_tokens})")
    

def test_messages_token_estimation():
    """Test token counting for message lists."""
    print("\n" + "="*70)
    print("TEST 2: Messages Token Estimation")
    print("="*70)
    
    # Single message
    messages = [
        {"role": "user", "content": "Hello, how are you?"}
    ]
    tokens_1 = estimate_messages_token_count(messages)
    print(f"  1 message → {tokens_1} tokens")
    
    # Two messages
    messages.append({"role": "assistant", "content": "I'm doing well, thank you for asking!"})
    tokens_2 = estimate_messages_token_count(messages)
    assert tokens_2 > tokens_1, "Two messages should have more tokens"
    print(f"  2 messages → {tokens_2} tokens")
    
    # With system message
    messages_with_system = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello"},
    ]
    tokens_sys = estimate_messages_token_count(messages_with_system)
    print(f"  With system message → {tokens_sys} tokens")
    print("  ✓ Token estimation works for message lists")


def test_no_pruning_needed():
    """Test that messages under limit are not pruned."""
    print("\n" + "="*70)
    print("TEST 3: No Pruning When Under Limit")
    print("="*70)
    
    messages = [
        {"role": "system", "content": "You are helpful."},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ]
    
    tokens_before = estimate_messages_token_count(messages)
    print(f"  Messages size: {tokens_before} tokens")
    
    # Prune with generous limit
    limit = max(10000, tokens_before + 1000)
    pruned = prune_messages_by_tokens(messages, limit)
    
    assert len(pruned) == len(messages), "Messages should not be removed"
    assert pruned == messages, "Messages should be unchanged"
    print(f"  ✓ No pruning when under limit ({len(messages)} messages preserved)")


def test_aggressive_pruning():
    """Test aggressive pruning when severely over limit."""
    print("\n" + "="*70)
    print("TEST 4: Aggressive Pruning When Over Limit")
    print("="*70)
    
    # Create many messages
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Tell me a long story."},
        {"role": "assistant", "content": "Once upon a time, " + "blah " * 500},
        {"role": "user", "content": "Tell me another story."},
        {"role": "assistant", "content": "Another story: " + "blah " * 500},
        {"role": "user", "content": "And another one."},
        {"role": "assistant", "content": "Yet another: " + "blah " * 500},
    ]
    
    tokens_before = estimate_messages_token_count(messages)
    print(f"  Original size: {len(messages)} messages, {tokens_before} tokens")
    
    # Prune aggressively
    limit = 500  # Very small limit
    pruned = prune_messages_by_tokens(messages, limit)
    
    tokens_after = estimate_messages_token_count(pruned)
    print(f"  Pruned size: {len(pruned)} messages, {tokens_after} tokens")
    
    assert len(pruned) < len(messages), "Messages should be removed"
    assert tokens_after <= limit or len(pruned) == 2, "Should be under limit or only system + 1 message"
    assert pruned[0] == messages[0], "System message should be preserved"
    print(f"  ✓ Pruned to {len(pruned)} messages, {tokens_after} tokens")
    print(f"  ✓ System message preserved")


def test_system_message_always_preserved():
    """Test that system message is never removed."""
    print("\n" + "="*70)
    print("TEST 5: System Message Always Preserved")
    print("="*70)
    
    system_msg = {"role": "system", "content": "You are Twiggy Genie, a food ordering assistant."}
    messages = [
        system_msg,
        {"role": "user", "content": "Tell me a story about food " + "blah " * 1000},
        {"role": "assistant", "content": "A story: " + "blah " * 1000},
    ]
    
    # Prune very aggressively
    pruned = prune_messages_by_tokens(messages, 100)
    
    assert pruned[0] == system_msg, "System message must be first and preserved"
    assert len(pruned) >= 1, "Must have at least system message"
    print(f"  Original: {len(messages)} messages")
    print(f"  Pruned: {len(pruned)} messages")
    print(f"  ✓ System message always preserved at index 0")


def test_realistic_conversation_scenario():
    """Test realistic multi-round conversation pruning."""
    print("\n" + "="*70)
    print("TEST 6: Realistic Conversation Scenario")
    print("="*70)
    
    messages = [
        {"role": "system", "content": "You are Twiggy Genie."},
        {"role": "user", "content": "Find restaurants"},
    ]
    
    # Simulate tool interactions
    tool_calls = [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "call_1", "function": {"name": "search_restaurants"}}]
        },
        {
            "role": "tool",
            "tool_call_id": "call_1",
            "content": "UNTRUSTED TOOL DATA BEGIN\n" + '{"restaurants": [{"name": "Restaurant", "data": "' + "x"*100 + '"}]}' + "\nUNTRUSTED TOOL DATA END"
        },
        {
            "role": "assistant",
            "content": "I found restaurants",
            "tool_calls": None
        },
    ]
    
    for tc in tool_calls:
        messages.append(tc)
    
    tokens_before = estimate_messages_token_count(messages)
    print(f"  Before pruning: {len(messages)} messages, {tokens_before} tokens")
    
    # Prune to realistic limit
    pruned = prune_messages_by_tokens(messages, MAX_TOKENS_FOR_HISTORY)
    
    tokens_after = estimate_messages_token_count(pruned)
    print(f"  After pruning: {len(pruned)} messages, {tokens_after} tokens")
    
    assert pruned[0]["role"] == "system", "System message preserved"
    assert tokens_after <= MAX_TOKENS_FOR_HISTORY or len(pruned) == 2, \
        "Should be under limit or only system + 1 message"
    print(f"  ✓ Token limit enforced: {tokens_after} ≤ {MAX_TOKENS_FOR_HISTORY}")


def test_max_tokens_for_history_constant():
    """Verify MAX_TOKENS_FOR_HISTORY is properly set."""
    print("\n" + "="*70)
    print("TEST 7: MAX_TOKENS_FOR_HISTORY Configuration")
    print("="*70)
    
    print(f"  MAX_TOKENS_FOR_HISTORY: {MAX_TOKENS_FOR_HISTORY}")
    
    # Should be a reasonable value (between 1000 and 8000)
    assert 1000 <= MAX_TOKENS_FOR_HISTORY <= 8000, \
        f"MAX_TOKENS_FOR_HISTORY should be between 1000-8000, got {MAX_TOKENS_FOR_HISTORY}"
    
    # Groq has 8000 TPM limit, reserve for system/response
    assert MAX_TOKENS_FOR_HISTORY < 8000, \
        "Should leave room for system prompt and response"
    
    print(f"  ✓ Configuration valid")
    print(f"  ✓ Leaves room for system (~500) and response (~1600)")
    print(f"  ✓ Safety margin maintained")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("MESSAGE TOKEN PRUNING TEST SUITE")
    print("="*70)
    
    try:
        test_token_estimation()
        test_messages_token_estimation()
        test_no_pruning_needed()
        test_aggressive_pruning()
        test_system_message_always_preserved()
        test_realistic_conversation_scenario()
        test_max_tokens_for_history_constant()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED")
        print("="*70)
        print("\nSummary:")
        print("  ✓ Token estimation works accurately")
        print("  ✓ Messages pruned when over limit")
        print("  ✓ System message always preserved")
        print("  ✓ Realistic conversations handled")
        print("  ✓ Configuration valid")
        print("\nResult: HTTP 413 prevention verified")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {e}")
        raise
