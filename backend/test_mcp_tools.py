
import asyncio
from app.mcp.server import mcp_server


async def main():
    tools = await mcp_server.list_tools()

    print("\nREGISTERED MCP TOOLS:\n")

    for index, tool in enumerate(tools, start=1):
        print(f"{index}. {tool.name}")

    print(f"\nTOTAL TOOLS: {len(tools)}")

    expected = {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "remove_from_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }

    actual = {tool.name for tool in tools}

    missing = expected - actual

    if not missing:
        print("\nSUCCESS: All 9 MCP tools are registered!")
    else:
        print("\nMISSING TOOLS:", missing)


if __name__ == "__main__":
    asyncio.run(main())
