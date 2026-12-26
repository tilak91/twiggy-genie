
from app.services.ai_agent import MCP_TOOLS

print("\n===== TWIGGY GENIE AI TOOLS =====")

names = []

for tool in MCP_TOOLS:
    # MCP_TOOLS contains dicts with "name" and "description" keys
    name = tool.get("name")

    if name:
        names.append(name)
        print(f"SUCCESS: {name}")

print("\nTotal AI tools:", len(names))

assert "place_order" in names
assert "preview_order" in names
assert "view_cart" in names
assert "search_restaurants" in names
assert "get_menu" in names
assert "add_to_cart" in names
assert "remove_from_cart" in names
assert "track_order" in names
assert "cancel_order" in names
assert len(names) == 9

print("\nSUCCESS: All 9 AI tools are registered!")
