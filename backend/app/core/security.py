import os
import logging
from pathlib import Path
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from fastapi import HTTPException
from dotenv import load_dotenv

BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=BACKEND_ENV)

logger = logging.getLogger(__name__)

SECRET_KEY = os.getenv("JWT_SECRET")
if not SECRET_KEY:
    logger.warning("JWT_SECRET not set in environment - using development default")
    SECRET_KEY = "local-development-secret-change-before-deployment"

ALGORITHM = "HS256"
# Reduced from 7 days to 1 hour for better security
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def create_access_token(user_id: str, expires_delta: timedelta | None = None) -> str:
    """
    Create a JWT access token for a user.
    
    Args:
        user_id: The user's ID
        expires_delta: Custom expiration time delta. Defaults to 1 hour.
    
    Returns:
        Encoded JWT token
        
    Raises:
        ValueError: If user_id is empty or invalid
    """
    if not user_id or not isinstance(user_id, str):
        raise ValueError("Invalid user_id")
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    logger.info(f"Token created for user: {user_id}")
    return token


def verify_token(token: str) -> str:
    """
    Verify JWT token signature, expiry, and extract user_id.
    
    Args:
        token: JWT token string
        
    Returns:
        User ID (sub claim)
        
    Raises:
        HTTPException: If token is invalid, expired, or malformed
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id:
            logger.warning("Token has missing 'sub' claim")
            raise HTTPException(
                status_code=401,
                detail="Invalid token claims",
            )
        
        return user_id
    except JWTError as e:
        logger.warning(f"JWT verification failed: {str(e)}")
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )
    except Exception as e:
        logger.error(f"Unexpected token verification error: {str(e)}")
        raise HTTPException(
            status_code=401,
            detail="Token validation error",
        )


def check_admin_role(user: dict) -> dict:
    """
    Verify that user has admin role.
    
    Raises HTTPException 403 if user is not admin.
    Returns user dict if admin.
    """
    role = user.get("role", "user")
    
    if not isinstance(role, str) or role.lower() != "admin":
        logger.warning(f"Non-admin user attempted admin access: role={role}")
        raise HTTPException(
            status_code=403,
            detail="Admin access required",
        )
    
    logger.info(f"Admin access granted to user: {user.get('_id')}")
    return user
