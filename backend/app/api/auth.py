
from uuid import uuid4
import logging

from fastapi import APIRouter, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.profile import UserProfile
from app.database.connection import database
from app.core.security import create_access_token

router = APIRouter(prefix="/api/eval", tags=["Authentication"])
limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger(__name__)


@router.post("/token")
@limiter.limit("10/minute")
async def create_user_token(request: Request, profile: UserProfile):
    try:
        user_id = str(uuid4())

        user_document = {
            "_id": user_id,
            "diet": profile.diet,
            "allergens": profile.allergens,
            "city": profile.city,
            "budget": profile.budget,
        }

        database.users.insert_one(user_document)
        logger.info(f"User created: {user_id}, city={profile.city}, diet={profile.diet}")

        token = create_access_token(user_id)

        return {"token": token}

    except Exception as error:
        logger.error(f"Token creation failed: {type(error).__name__}")
        raise HTTPException(
            status_code=500,
            detail="Could not create user token"
        )
