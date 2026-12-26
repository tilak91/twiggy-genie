
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.services.order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)


@router.post("/preview")
async def preview_order_endpoint(
    current_user: dict = Depends(get_current_user),
):
    """
    Preview checkout containing dishes from multiple restaurants.
    """
    return preview_order(current_user)


@router.post("/place")
async def place_order_endpoint(
    request: PlaceOrderRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Place a combined checkout and create separate restaurant orders.
    """
    return place_order(
        user=current_user,
        confirmation_id=request.confirmation_id,
    )


@router.get("/track/{order_id}")
async def track_order_endpoint(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Track an individual restaurant order.
    """
    return track_order(
        user=current_user,
        order_id=order_id,
    )


@router.post("/cancel/{order_id}")
async def cancel_order_endpoint(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Cancel an individual restaurant order.
    """
    return cancel_order(
        user=current_user,
        order_id=order_id,
    )
