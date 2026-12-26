
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv

BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=BACKEND_ENV)

TIMEOUT_SECONDS = 20


def _get_searxng_url() -> str:
    return os.getenv("SEARXNG_URL", "http://127.0.0.1:8080").rstrip("/")


async def search_web(query: str, limit: int = 5) -> dict:
    """
    Search the web through the local SearXNG instance.
    Returns clean search results without exposing internal metadata.
    """

    query = query.strip()

    if not query:
        raise ValueError("Search query cannot be empty.")

    if len(query) > 500:
        raise ValueError("Search query is too long.")

    if not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20.")

    params = {
        "q": query,
        "format": "json",
        "safesearch": 1,
    }

    try:
        async with httpx.AsyncClient(
            timeout=TIMEOUT_SECONDS
        ) as client:

            response = await client.get(
                f"{_get_searxng_url()}/search",
                params=params,
            )

            response.raise_for_status()
            data = response.json()

        results = []

        for item in data.get("results", [])[:limit]:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
                "engine": item.get("engine", ""),
            })

        return {
            "success": True,
            "query": query,
            "count": len(results),
            "results": results,
        }

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"SearXNG returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to connect to SearXNG. Check whether Docker is running."
        ) from exc

    except ValueError:
        raise RuntimeError(
            "SearXNG returned an invalid JSON response."
        )
