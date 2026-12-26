from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.dependencies import get_current_user
from app.database.connection import database


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"],
)


class NotificationResponse(BaseModel):
    id: str
    type: str  # order_placed, order_accepted, order_delivered, etc.
    message: str
    read: bool
    created_at: datetime


@router.get("", response_model=list[NotificationResponse])
async def get_notifications(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    """
    Get user's notifications with pagination.
    
    Returns notifications sorted by creation date (newest first).
    """
    user_id = current_user["_id"]
    
    # Query notifications for this user
    notifications = list(
        database.notifications.find({
            "user_id": user_id,
        })
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    
    # Format response
    result = []
    for notif in notifications:
        result.append(
            NotificationResponse(
                id=str(notif.get("_id", "")),
                type=notif.get("type", "unknown"),
                message=notif.get("message", ""),
                read=notif.get("read", False),
                created_at=notif.get("created_at", datetime.now()),
            )
        )
    
    return result


@router.post("/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Mark a specific notification as read.
    """
    user_id = current_user["_id"]
    
    from bson import ObjectId
    
    try:
        notif_id = ObjectId(notification_id)
    except:
        raise HTTPException(
            status_code=400,
            detail="Invalid notification ID",
        )
    
    result = database.notifications.update_one(
        {
            "_id": notif_id,
            "user_id": user_id,
        },
        {
            "$set": {
                "read": True,
                "read_at": datetime.now(),
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Notification not found",
        )
    
    return {
        "status": "success",
        "message": "Notification marked as read",
    }


@router.post("/read-all")
async def mark_all_notifications_as_read(
    current_user: dict = Depends(get_current_user),
):
    """
    Mark all user's notifications as read.
    """
    user_id = current_user["_id"]
    
    result = database.notifications.update_many(
        {
            "user_id": user_id,
            "read": False,
        },
        {
            "$set": {
                "read": True,
                "read_at": datetime.now(),
            }
        }
    )
    
    return {
        "status": "success",
        "updated_count": result.modified_count,
        "message": f"Marked {result.modified_count} notifications as read",
    }
