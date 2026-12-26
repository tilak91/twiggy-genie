from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.dependencies import get_current_user
from app.database.connection import database


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
)


class OrderItemResponse(BaseModel):
    name: str
    quantity: int
    price: float
    subtotal: float


class RestaurantOrderResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[OrderItemResponse]
    total: float


class OrderHistoryResponse(BaseModel):
    order_id: str
    checkout_id: str
    status: str
    total: float
    created_at: datetime
    restaurants: list[RestaurantOrderResponse]
    items_count: int


@router.get("/history", response_model=list[OrderHistoryResponse])
async def get_order_history(
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve authenticated user's order history.
    
    - Sorted by created_at DESC (newest first)
    - Limited and paginated
    - Includes restaurant groupings and items with quantities/prices
    """
    user_id = current_user["_id"]
    
    # Query orders for this user, sorted by creation date descending
    orders = list(
        database.orders.find({
            "user_id": user_id,
        })
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    
    # Format response
    result = []
    for order in orders:
        # Build restaurant groupings supporting both current per-restaurant order docs
        # (top-level restaurant_id/restaurant_name/items/total) and legacy nested 'restaurants' docs.
        restaurants = []
        items_count = 0

        if order.get("restaurants"):
            for restaurant_order in order.get("restaurants", []):
                restaurant_items = [
                    OrderItemResponse(
                        name=item.get("name", ""),
                        quantity=item.get("quantity", 1),
                        price=item.get("price", 0),
                        subtotal=item.get("subtotal", item.get("price", 0) * item.get("quantity", 1)),
                    )
                    for item in restaurant_order.get("items", [])
                ]
                items_count += sum(item.quantity for item in restaurant_items)

                restaurants.append(
                    RestaurantOrderResponse(
                        restaurant_id=restaurant_order.get("restaurant_id", ""),
                        restaurant_name=restaurant_order.get("restaurant_name", ""),
                        items=restaurant_items,
                        total=restaurant_order.get("total", 0),
                    )
                )
        else:
            raw_items = order.get("items", [])
            restaurant_items = [
                OrderItemResponse(
                    name=item.get("name", ""),
                    quantity=item.get("quantity", 1),
                    price=item.get("price", 0),
                    subtotal=item.get("subtotal", item.get("price", 0) * item.get("quantity", 1)),
                )
                for item in raw_items
            ]
            items_count = sum(item.quantity for item in restaurant_items)

            restaurant_id = str(order.get("restaurant_id", ""))
            restaurant_name = order.get("restaurant_name") or ""
            if not restaurant_name and restaurant_id:
                rest_doc = database.restaurants.find_one({"id": restaurant_id}, {"_id": 0, "name": 1})
                if rest_doc:
                    restaurant_name = rest_doc.get("name", "")

            if restaurant_id or restaurant_items:
                restaurants.append(
                    RestaurantOrderResponse(
                        restaurant_id=restaurant_id,
                        restaurant_name=restaurant_name or restaurant_id,
                        items=restaurant_items,
                        total=order.get("total", 0),
                    )
                )

        result.append(
            OrderHistoryResponse(
                order_id=order.get("order_id", ""),
                checkout_id=order.get("checkout_id") or order.get("order_id", ""),
                status=order.get("status", "UNKNOWN"),
                total=order.get("total", 0),
                created_at=order.get("created_at", datetime.now()),
                restaurants=restaurants,
                items_count=items_count,
            )
        )
    
    return result
