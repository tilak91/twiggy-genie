"""
Comprehensive test suite for Groq tool-call ID fix.

Tests that:
1. Tool call IDs are correctly preserved from Groq response
2. Each tool result message has matching tool_call_id at message level
3. Multiple tool calls get individual messages
4. Tool results are not nested in content but at message level
5. Full conversation history maintains proper structure
"""

import asyncio
import json
import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.services.ai_agent import run_genie_agent


@pytest.mark.asyncio
async def test_single_tool_call_message_structure():
    """
    Test that a single tool call produces:
    1. Assistant message with tool_calls array
    2. Individual role="tool" messages with tool_call_id at message level
    """
    print("\n" + "="*70)
    print("TEST 1: Single Tool Call Message Structure")
    print("="*70)
    
    # Mock Groq response with single tool call
    mock_tool_call = Mock()
    mock_tool_call.id = "call_12345"
    mock_tool_call.function.name = "search_restaurants"
    mock_tool_call.function.arguments = json.dumps({
        "query": "vegetarian restaurants",
        "user_latitude": 40.7128,
        "user_longitude": -74.0060,
        "limit": 5
    })
    
    mock_message = Mock()
    mock_message.content = None
    mock_message.tool_calls = [mock_tool_call]
    
    mock_response = Mock()
    mock_response.choices = [Mock(message=mock_message)]
    
    # Mock MCP tool result
    mock_mcp_result = {
        "restaurants": [
            {"id": "rest_1", "name": "Green Leaf", "vegetarian": True}
        ]
    }
    
    with patch('app.services.ai_agent.groq_client') as mock_groq:
        with patch('app.services.ai_agent.call_mcp_tool', new_callable=AsyncMock) as mock_mcp:
            mock_groq.chat.completions.create = AsyncMock(
                side_effect=[mock_response, mock_response]  # First call with tool, second without
            )
            mock_mcp.return_value = mock_mcp_result
            
            # Mock second Groq response (after tool execution) - final response
            mock_final_message = Mock()
            mock_final_message.content = "I found some great vegetarian restaurants for you!"
            mock_final_message.tool_calls = None
            mock_final_response = Mock()
            mock_final_response.choices = [Mock(message=mock_final_message)]
            
            mock_groq.chat.completions.create.side_effect = [
                mock_response,  # First: tool call request
                mock_final_response  # Second: final response
            ]
            
            result = await run_genie_agent(
                user_message="Find vegetarian restaurants",
                token="test_token",
                user_latitude=40.7128,
                user_longitude=-74.0060,
            )
            
            # Verify MCP was called
            mock_mcp.assert_called_once()
            
            # Verify the second Groq call (tool result round) has correct structure
            second_call = mock_groq.chat.completions.create.call_args_list[1]
            messages = second_call[1]['messages']
            
            # Find assistant message with tool_calls
            assistant_msg = None
            tool_msg = None
            
            for msg in messages:
                if msg.get('role') == 'assistant' and msg.get('tool_calls'):
                    assistant_msg = msg
                if msg.get('role') == 'tool':
                    tool_msg = msg
            
            assert assistant_msg is not None, "Assistant message with tool_calls not found"
            assert tool_msg is not None, "Tool response message not found"
            
            # KEY ASSERTION: tool_call_id must be at message level, not in content
            assert 'tool_call_id' in tool_msg, "tool_call_id missing from role='tool' message"
            assert tool_msg['tool_call_id'] == "call_12345", f"tool_call_id mismatch: {tool_msg['tool_call_id']}"
            
            # Verify content is not JSON-encoded dict
            assert isinstance(tool_msg['content'], str), "Tool content must be string"
            
            print("✓ Assistant message has tool_calls array")
            print(f"✓ Tool response has tool_call_id at message level: {tool_msg['tool_call_id']}")
            print("✓ Tool content is string, not nested dict")
            print(f"\nResult: {result}")


@pytest.mark.asyncio
async def test_multiple_tool_calls_individual_messages():
    """
    Test that multiple tool calls each get their own role="tool" message
    with individual tool_call_id values
    """
    print("\n" + "="*70)
    print("TEST 2: Multiple Tool Calls Get Individual Messages")
    print("="*70)
    
    # Mock Groq response with multiple tool calls
    mock_tool_call_1 = Mock()
    mock_tool_call_1.id = "call_11111"
    mock_tool_call_1.function.name = "search_restaurants"
    mock_tool_call_1.function.arguments = json.dumps({"query": "restaurants"})
    
    mock_tool_call_2 = Mock()
    mock_tool_call_2.id = "call_22222"
    mock_tool_call_2.function.name = "get_menu"
    mock_tool_call_2.function.arguments = json.dumps({"restaurant_id": "rest_1"})
    
    mock_message = Mock()
    mock_message.content = None
    mock_message.tool_calls = [mock_tool_call_1, mock_tool_call_2]
    
    mock_response = Mock()
    mock_response.choices = [Mock(message=mock_message)]
    
    with patch('app.services.ai_agent.groq_client') as mock_groq:
        with patch('app.services.ai_agent.call_mcp_tool', new_callable=AsyncMock) as mock_mcp:
            # Mock final response
            mock_final_message = Mock()
            mock_final_message.content = "Here are the restaurants and menus"
            mock_final_message.tool_calls = None
            mock_final_response = Mock()
            mock_final_response.choices = [Mock(message=mock_final_message)]
            
            mock_groq.chat.completions.create = AsyncMock(side_effect=[
                mock_response,  # First: tool calls request
                mock_final_response  # Second: final response
            ])
            
            mock_mcp.side_effect = [
                {"restaurants": [{"id": "rest_1"}]},  # search_restaurants result
                {"menu": [{"name": "Veg Biryani"}]}     # get_menu result
            ]
            
            result = await run_genie_agent(
                user_message="Find restaurants and get menu",
                token="test_token",
            )
            
            # Verify MCP was called twice
            assert mock_mcp.call_count == 2, f"Expected 2 MCP calls, got {mock_mcp.call_count}"
            
            # Verify the second Groq call has individual tool messages
            second_call = mock_groq.chat.completions.create.call_args_list[1]
            messages = second_call[1]['messages']
            
            # Count tool messages
            tool_messages = [msg for msg in messages if msg.get('role') == 'tool']
            assert len(tool_messages) == 2, f"Expected 2 tool messages, got {len(tool_messages)}"
            
            # Verify each has unique tool_call_id
            tool_ids = {msg['tool_call_id'] for msg in tool_messages}
            assert "call_11111" in tool_ids, "call_11111 not found in tool messages"
            assert "call_22222" in tool_ids, "call_22222 not found in tool messages"
            
            print(f"✓ Generated {len(tool_messages)} individual tool messages")
            print(f"✓ Tool IDs correctly preserved: {tool_ids}")
            print(f"\nResult: {result}")


@pytest.mark.asyncio
async def test_tool_call_id_matching():
    """
    Test that tool_call_id from assistant message matches
    tool_call_id in corresponding tool response message
    """
    print("\n" + "="*70)
    print("TEST 3: Tool Call ID Matching")
    print("="*70)
    
    tool_id = "call_matching_12345"
    
    mock_tool_call = Mock()
    mock_tool_call.id = tool_id
    mock_tool_call.function.name = "search_restaurants"
    mock_tool_call.function.arguments = json.dumps({"query": "restaurants"})
    
    mock_message = Mock()
    mock_message.content = None
    mock_message.tool_calls = [mock_tool_call]
    
    mock_response = Mock()
    mock_response.choices = [Mock(message=mock_message)]
    
    with patch('app.services.ai_agent.groq_client') as mock_groq:
        with patch('app.services.ai_agent.call_mcp_tool', new_callable=AsyncMock) as mock_mcp:
            mock_final_message = Mock()
            mock_final_message.content = "Done"
            mock_final_message.tool_calls = None
            mock_final_response = Mock()
            mock_final_response.choices = [Mock(message=mock_final_message)]
            
            mock_groq.chat.completions.create = AsyncMock(side_effect=[
                mock_response,
                mock_final_response
            ])
            
            mock_mcp.return_value = {"result": "success"}
            
            result = await run_genie_agent(
                user_message="Find restaurants",
                token="test_token",
            )
            
            second_call = mock_groq.chat.completions.create.call_args_list[1]
            messages = second_call[1]['messages']
            
            # Extract IDs from both message types
            tool_call_id_in_assistant = None
            tool_call_id_in_tool_msg = None
            
            for msg in messages:
                if msg.get('role') == 'assistant' and msg.get('tool_calls'):
                    tool_call_id_in_assistant = msg['tool_calls'][0]['id']
                if msg.get('role') == 'tool':
                    tool_call_id_in_tool_msg = msg.get('tool_call_id')
            
            assert tool_call_id_in_assistant == tool_id, \
                f"Assistant tool call ID mismatch: {tool_call_id_in_assistant}"
            assert tool_call_id_in_tool_msg == tool_id, \
                f"Tool message ID mismatch: {tool_call_id_in_tool_msg}"
            assert tool_call_id_in_assistant == tool_call_id_in_tool_msg, \
                "Tool call IDs do not match between assistant and tool messages"
            
            print(f"✓ Tool ID in assistant message: {tool_call_id_in_assistant}")
            print(f"✓ Tool ID in tool message: {tool_call_id_in_tool_msg}")
            print("✓ IDs match correctly")


@pytest.mark.asyncio
async def test_tool_error_handling_preserves_id():
    """
    Test that tool errors also preserve tool_call_id correctly
    """
    print("\n" + "="*70)
    print("TEST 4: Tool Error Handling Preserves ID")
    print("="*70)
    
    tool_id = "call_error_test"
    
    mock_tool_call = Mock()
    mock_tool_call.id = tool_id
    mock_tool_call.function.name = "search_restaurants"
    mock_tool_call.function.arguments = json.dumps({"query": "invalid"})
    
    mock_message = Mock()
    mock_message.content = None
    mock_message.tool_calls = [mock_tool_call]
    
    mock_response = Mock()
    mock_response.choices = [Mock(message=mock_message)]
    
    with patch('app.services.ai_agent.groq_client') as mock_groq:
        with patch('app.services.ai_agent.call_mcp_tool', new_callable=AsyncMock) as mock_mcp:
            # Simulate MCP tool failure
            mock_mcp.side_effect = Exception("MCP tool failed")
            
            mock_final_message = Mock()
            mock_final_message.content = "I encountered an error"
            mock_final_message.tool_calls = None
            mock_final_response = Mock()
            mock_final_response.choices = [Mock(message=mock_final_message)]
            
            mock_groq.chat.completions.create = AsyncMock(side_effect=[
                mock_response,
                mock_final_response
            ])
            
            result = await run_genie_agent(
                user_message="Find restaurants",
                token="test_token",
            )
            
            second_call = mock_groq.chat.completions.create.call_args_list[1]
            messages = second_call[1]['messages']
            
            # Verify error is still in a properly formatted tool message
            tool_messages = [msg for msg in messages if msg.get('role') == 'tool']
            assert len(tool_messages) > 0, "No tool messages found"
            
            error_tool_msg = tool_messages[0]
            assert error_tool_msg['tool_call_id'] == tool_id, \
                f"Error tool message has wrong ID: {error_tool_msg['tool_call_id']}"
            assert 'error' in error_tool_msg['content'].lower(), \
                "Error not mentioned in tool content"
            
            print(f"✓ Error preserved with correct tool_call_id: {tool_id}")
            print(f"✓ Error content: {error_tool_msg['content'][:100]}...")


async def run_all_tests():
    """Run all tests in sequence"""
    tests = [
        test_single_tool_call_message_structure,
        test_multiple_tool_calls_individual_messages,
        test_tool_call_id_matching,
        test_tool_error_handling_preserves_id,
    ]
    
    print("\n" + "="*70)
    print("GROQ TOOL-CALL ID FIX TEST SUITE")
    print("="*70)
    
    for test in tests:
        try:
            await test()
            print("\n✓ PASSED")
        except AssertionError as e:
            print(f"\n✗ FAILED: {e}")
            raise
        except Exception as e:
            print(f"\n✗ ERROR: {type(e).__name__}: {e}")
            raise
    
    print("\n" + "="*70)
    print("ALL TESTS PASSED!")
    print("="*70)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
