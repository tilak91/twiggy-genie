
import logging
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import verify_token
from app.database.connection import database

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    Extract and verify JWT token, return authenticated user.
    
    Raises HTTPException if token is invalid/expired or user not found.
    """
    token = credentials.credentials

    # Use the centralized verify_token function
    user_id = verify_token(token)
    
    # Verify user still exists in database
    user = database.users.find_one({"_id": user_id})

    if not user:
        logger.warning(f"User not found in database: {user_id}")
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    logger.debug(f"User authenticated: {user_id}")
    return user
