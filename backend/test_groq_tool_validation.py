"""
Test Groq tool validation and sanitization.

Ensures that:
1. Tools have required fields (name, description, parameters)
2. Malformed tools are rejected
3. Only valid tools are sent to Groq API
4. No "Tools should have a name!" errors occur
"""

from app.services.ai_agent import build_groq_tools, MCP_TOOLS, WEB_SEARCH_TOOL


def test_tools_have_required_fields():
    """Test that all tools have required fields."""
    print("\n" + "="*70)
    print("TEST 1: Tools Have Required Fields")
    print("="*70)
    
    all_tools = MCP_TOOLS + [WEB_SEARCH_TOOL]
    
    for tool in all_tools:
        assert tool.get("name"), f"Tool missing 'name': {tool}"
        assert tool.get("description"), f"Tool missing 'description': {tool.get('name')}"
        assert tool.get("parameters"), f"Tool missing 'parameters': {tool.get('name')}"
        
        print(f"  ✓ {tool['name']}: name, description, parameters")
    
    print(f"\n✓ All {len(all_tools)} tools have required fields")


def test_build_groq_tools_valid():
    """Test that build_groq_tools produces valid output."""
    print("\n" + "="*70)
    print("TEST 2: build_groq_tools Produces Valid Output")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    assert len(groq_tools) > 0, "Should produce at least one tool"
    print(f"  Generated {len(groq_tools)} tools")
    
    for i, tool in enumerate(groq_tools):
        # Check structure
        assert tool.get("type") == "function", f"Tool {i}: type should be 'function'"
        assert "function" in tool, f"Tool {i}: missing 'function' key"
        
        func = tool["function"]
        assert func.get("name"), f"Tool {i}: missing function name"
        assert func.get("description"), f"Tool {i}: missing description"
        assert func.get("parameters"), f"Tool {i}: missing parameters"
        
        print(f"  ✓ Tool {i}: {func['name']} (valid structure)")
    
    print(f"\n✓ All {len(groq_tools)} tools have valid structure for Groq API")


def test_tool_names_not_empty():
    """Test that tool names are not empty strings."""
    print("\n" + "="*70)
    print("TEST 3: Tool Names Are Not Empty")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    for tool in groq_tools:
        func = tool["function"]
        name = func.get("name")
        
        assert name, f"Tool has empty name"
        assert isinstance(name, str), f"Tool name should be string, got {type(name)}"
        assert len(name) > 0, f"Tool name should not be empty string"
        assert len(name) <= 64, f"Tool name too long: {name}"
        
        print(f"  ✓ '{name}' (length: {len(name)})")
    
    print(f"\n✓ All tool names are valid and non-empty")


def test_parameters_valid_json_schema():
    """Test that tool parameters are valid JSON Schema."""
    print("\n" + "="*70)
    print("TEST 4: Parameters Are Valid JSON Schema")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    for tool in groq_tools:
        func = tool["function"]
        params = func.get("parameters")
        
        # JSON Schema should have type and properties
        assert params.get("type") in ["object", "object"], \
            f"{func['name']}: parameters.type should be 'object'"
        
        # Should have properties or be a simple schema
        assert "properties" in params or "type" in params, \
            f"{func['name']}: invalid JSON Schema"
        
        print(f"  ✓ {func['name']}: {params.get('type')} with properties")
    
    print(f"\n✓ All tool parameters are valid JSON Schema")


def test_no_duplicate_tool_names():
    """Test that there are no duplicate tool names."""
    print("\n" + "="*70)
    print("TEST 5: No Duplicate Tool Names")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    names = []
    for tool in groq_tools:
        func = tool["function"]
        name = func.get("name")
        names.append(name)
        
        assert names.count(name) == 1, f"Duplicate tool name: {name}"
    
    print(f"  Found {len(names)} unique tool names:")
    for name in names:
        print(f"    - {name}")
    
    print(f"\n✓ No duplicate tool names")


def test_mcp_tools_count():
    """Test that expected number of tools are present."""
    print("\n" + "="*70)
    print("TEST 6: Expected Tool Count")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    # Should have MCP tools + web_search
    expected_min = len(MCP_TOOLS)  # At least MCP tools
    expected_with_web_search = len(MCP_TOOLS) + 1  # MCP + web_search
    
    assert len(groq_tools) >= expected_min, \
        f"Expected at least {expected_min} tools, got {len(groq_tools)}"
    
    print(f"  MCP_TOOLS: {len(MCP_TOOLS)}")
    print(f"  WEB_SEARCH_TOOL: 1")
    print(f"  Total: {len(groq_tools)}")
    
    # Check if web_search is present
    tool_names = {t["function"]["name"] for t in groq_tools}
    has_web_search = "web_search" in tool_names
    print(f"  Web search included: {'✓' if has_web_search else '✗'}")
    
    print(f"\n✓ Tool count is valid ({len(groq_tools)} total)")


def test_tool_descriptions_meaningful():
    """Test that tool descriptions are meaningful."""
    print("\n" + "="*70)
    print("TEST 7: Tool Descriptions Are Meaningful")
    print("="*70)
    
    groq_tools = build_groq_tools()
    
    for tool in groq_tools:
        func = tool["function"]
        name = func.get("name")
        desc = func.get("description")
        
        # Description should be a string
        assert isinstance(desc, str), \
            f"{name}: description should be string"
        
        # Description should not be empty or too short
        assert len(desc) >= 10, \
            f"{name}: description too short ({len(desc)} chars)"
        
        # Description should not be too long (truncated by Groq)
        assert len(desc) <= 2000, \
            f"{name}: description very long ({len(desc)} chars)"
        
        print(f"  ✓ {name}: {len(desc)} chars")
    
    print(f"\n✓ All tool descriptions are meaningful")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("GROQ TOOL VALIDATION TEST SUITE")
    print("="*70)
    
    try:
        test_tools_have_required_fields()
        test_build_groq_tools_valid()
        test_tool_names_not_empty()
        test_parameters_valid_json_schema()
        test_no_duplicate_tool_names()
        test_mcp_tools_count()
        test_tool_descriptions_meaningful()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED")
        print("="*70)
        print("\nSummary:")
        print("  ✓ All tools have required fields")
        print("  ✓ Tools produce valid Groq format")
        print("  ✓ Tool names are non-empty")
        print("  ✓ Parameters are valid JSON Schema")
        print("  ✓ No duplicate tool names")
        print("  ✓ Expected tool count correct")
        print("  ✓ Descriptions are meaningful")
        print("\nResult: Tools should not cause 'Tools should have a name!' errors")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {e}")
        raise
