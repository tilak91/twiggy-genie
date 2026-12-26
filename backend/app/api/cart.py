
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.services.cart_service import (
    add_to_cart,
    remove_from_cart,
    get_cart,
)
from app.core.dependencies import get_current_user
from app.database.connection import database


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class RemoveCartItemRequest(BaseModel):
    dish_id: str
    quantity: int | None = Field(default=None, ge=1, le=20)


@router.post("/add")
async def add_item(
    request: AddToCartRequest,
    current_user: dict = Depends(get_current_user),
):
    cart = add_to_cart(
        user=current_user,
        dish_id=request.dish_id,
        quantity=request.quantity,
    )

    return {
        "message": "Item added to multi-restaurant cart successfully",
        "cart": cart,
    }


@router.get("/view")
async def view_cart(
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["_id"]

    # Retrieve cart and migrate old single-restaurant carts.
    cart = get_cart(user_id)

    if not cart:
        return {
            "message": "Your cart is empty",
            "restaurant_count": 0,
            "cart": None,
        }

    # Fetch the saved cart.
    saved_cart = database.carts.find_one(
        {"user_id": user_id},
        {"_id": 0, "user_id": 0},
    )

    # Handle the possibility that find_one() returns None.
    if saved_cart is None:
        return {
            "message": "Your cart is empty",
            "restaurant_count": 0,
            "cart": None,
        }

    restaurants = saved_cart.get("restaurants", [])

    return {
        "message": "Multi-restaurant cart retrieved successfully",
        "restaurant_count": len(restaurants),
        "cart": saved_cart,
    }


@router.delete("/remove")
async def remove_item(
    request: RemoveCartItemRequest,
    current_user: dict = Depends(get_current_user),
):
    result = remove_from_cart(
        user_id=current_user["_id"],
        dish_id=request.dish_id,
        quantity=request.quantity,
    )

    return {
        "message": "Cart updated successfully",
        "cart": result,
    }
