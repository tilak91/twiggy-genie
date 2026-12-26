
import asyncio
import httpx

from app.services.ai_agent import call_mcp_tool


async def main():
    try:
        # Step 1: Create a fresh authenticated user
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://127.0.0.1:8000/api/eval/token",
                json={
                    "diet": "veg",
                    "allergens": [],
                    "city": "Hyderabad",
                    "budget": 500
                }
            )

            response.raise_for_status()
            token = response.json()["token"]

        print("USER TOKEN CREATED SUCCESSFULLY")

        # Step 2: Test MCP search_restaurants tool
        result = await call_mcp_tool(
            token=token,
            tool_name="search_restaurants",
            arguments={
                "cuisine": None,
                "only_open": True
            }
        )

        print("\nMCP CONNECTION SUCCESSFUL!")
        print("\nMCP RESULT:")
        print(result)

    except Exception as error:
        print("\nMCP TEST FAILED")
        print("Error type:", type(error).__name__)
        print("Error:", error)


if __name__ == "__main__":
    asyncio.run(main())
