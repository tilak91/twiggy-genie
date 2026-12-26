
import asyncio
import httpx
import json

from app.services.ai_agent import call_mcp_tool


async def main():
    try:
        # Step 1: Create a fresh user
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://127.0.0.1:8000/api/eval/token",
                json={
                    "diet": "veg",
                    "allergens": [],
                    "city": "Hyderabad",
                    "budget": 300
                }
            )

            response.raise_for_status()
            token = response.json()["token"]

        print("USER TOKEN CREATED SUCCESSFULLY")

        # Step 2: Call MCP get_menu
        result = await call_mcp_tool(
            token=token,
            tool_name="get_menu",
            arguments={
                "restaurant_id": "R058"
            }
        )

        # Step 3: Extract JSON from MCP response
        if result.get("isError"):
            raise RuntimeError(str(result))

        response_text = result["content"][0]["text"]
        menu_data = json.loads(response_text)

        # Step 4: Display menu summary
        print("\n========== MCP MENU TEST ==========")
        print("Restaurant:", menu_data["restaurant"]["name"])
        print("Total dishes:", menu_data["total_dish_count"])
        print("Matching dishes:", menu_data["matching_dish_count"])

        # Step 5: Display filtered dishes
        print("\n========== FILTERED DISHES ==========")

        for dish in menu_data["dishes"]:
            print(
                dish["id"],
                "|",
                dish["name"],
                "| ₹",
                dish["price"],
                "| Jain:",
                dish["jain_friendly"],
                "| Allergens:",
                dish["allergens"]
            )

        # Step 6: Validate results
        assert menu_data["matching_dish_count"] == 6
        assert all(
            dish["veg_type"] == "veg"
            and dish["price"] <= 300
            for dish in menu_data["dishes"]
        )

        print("\nSUCCESS: All menu filtering checks passed!")

    except Exception as error:
        print("\nMCP MENU TEST FAILED")
        print("Error type:", type(error).__name__)
        print("Error:", error)


if __name__ == "__main__":
    asyncio.run(main())
