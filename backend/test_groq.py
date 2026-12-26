
import asyncio

from app.services.ai_agent import (
    groq_client,
    MODEL_NAME,
    MCP_TOOLS
)


async def main():
    try:
        response = await groq_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": "Find restaurants in my city."
                }
            ],
            tools=MCP_TOOLS,
            tool_choice="auto",
            temperature=0.2,
        )

        print("\nGROQ CONNECTION SUCCESSFUL!")
        print("\nMODEL RESPONSE:")
        print(response.choices[0].message)

    except Exception as error:
        print("\nGROQ TEST FAILED")
        print("Error type:", type(error).__name__)
        print("Error message:", error)


if __name__ == "__main__":
    asyncio.run(main())
