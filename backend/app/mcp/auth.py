
from jose import JWTError, jwt
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.context import Context
from mcp.server.auth.middleware.auth_context import get_access_token

from app.core.security import SECRET_KEY, ALGORITHM
from app.database.connection import database


MCP_RESOURCE_URL = "http://127.0.0.1:8000/mcp"


class TwiggyTokenVerifier:

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload = jwt.decode(
                token,
                SECRET_KEY,
                algorithms=[ALGORITHM],
            )

            user_id = payload.get("sub")
            expiry = payload.get("exp")

            if not user_id or not expiry:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=["food:order"],
                expires_at=int(expiry),
                resource=MCP_RESOURCE_URL,
                subject=str(user_id),
                claims=payload,
            )

        except (JWTError, ValueError, TypeError):
            return None


def get_authenticated_user(ctx: Context) -> dict:
    access_token = get_access_token()

    if not access_token or not access_token.subject:
        raise ValueError("Authentication required")

    user = database.users.find_one({
        "_id": access_token.subject
    })

    if not user:
        raise ValueError("Authenticated user not found")

    return user
