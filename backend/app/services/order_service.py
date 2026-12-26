
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException

from app.database.connection import database


MAX_CHECKOUT_TOTAL = 2000
CONFIRMATION_EXPIRY_MINUTES = 10


def normalize_cart(cart: dict) -> dict:
    """Support both old and new cart structures."""

    if "restaurants" in cart:
        return cart

    restaurants = []

    if cart.get("restaurant_id") and cart.get("items"):
        restaurants.append({
            "restaurant_id": cart["restaurant_id"],
            "restaurant_name": "",
            "items": cart["items"],
        })

    return {
        **cart,
        "restaurants": restaurants,
    }


def validate_dish(user: dict, dish: dict):
    """Validate dietary preferences and allergens."""

    diet = user.get("diet", "nonveg")
    veg_type = str(dish.get("veg_type", "")).lower()

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish['name']} is not vegetarian",
        )

    if diet == "jain" and (
        veg_type != "veg"
        or not dish.get("jain_friendly", False)
    ):
        raise HTTPException(
            status_code=400,
            detail=f"{dish['name']} is not Jain-friendly",
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish['name']} is not allowed for an eggetarian",
        )

    user_allergens = {
        str(a).strip().lower()
        for a in user.get("allergens", [])
    }

    dish_allergens = {
        str(a).strip().lower()
        for a in dish.get("allergens", [])
    }

    if user_allergens.intersection(dish_allergens):
        raise HTTPException(
            status_code=400,
            detail=f"{dish['name']} contains a restricted allergen",
        )


def get_cart_snapshot(cart: dict) -> list:
    """Create a stable representation of the current cart."""

    snapshot = []

    for restaurant_cart in cart.get("restaurants", []):
        items = sorted(
            [
                {
                    "dish_id": item["dish_id"],
                    "quantity": item["quantity"],
                }
                for item in restaurant_cart["items"]
            ],
            key=lambda item: item["dish_id"],
        )

        snapshot.append({
            "restaurant_id": restaurant_cart["restaurant_id"],
            "items": items,
        })

    return sorted(
        snapshot,
        key=lambda item: item["restaurant_id"],
    )


def preview_order(user: dict):
    """Preview a complete multi-restaurant checkout."""

    user_id = user["_id"]

    raw_cart = database.carts.find_one({
        "user_id": user_id,
    })

    if not raw_cart:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty",
        )

    cart = normalize_cart(raw_cart)
    restaurant_carts = cart.get("restaurants", [])

    if not restaurant_carts:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty",
        )

    checkout_restaurants = []
    checkout_total = 0
    checkout_prep_minutes = 0

    for restaurant_cart in restaurant_carts:

        restaurant = database.restaurants.find_one({
            "id": restaurant_cart["restaurant_id"],
        })

        if not restaurant:
            raise HTTPException(
                status_code=404,
                detail="Restaurant not found",
            )

        if restaurant["city"].lower() != user["city"].lower():
            raise HTTPException(
                status_code=403,
                detail=f"{restaurant['name']} is outside your registered city",
            )

        if not restaurant.get("is_open", False):
            raise HTTPException(
                status_code=400,
                detail=f"{restaurant['name']} is currently closed",
            )

        items = []
        restaurant_total = 0
        restaurant_prep_minutes = 0

        for cart_item in restaurant_cart["items"]:

            quantity = cart_item["quantity"]

            if not isinstance(quantity, int) or quantity < 1:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid item quantity",
                )

            dish = database.dishes.find_one({
                "id": cart_item["dish_id"],
                "restaurant_id": restaurant["id"],
            })

            if not dish:
                raise HTTPException(
                    status_code=400,
                    detail=f"Dish {cart_item['dish_id']} is no longer available",
                )

            validate_dish(user, dish)

            subtotal = dish["price"] * quantity
            restaurant_total += subtotal

            prep_minutes = dish.get("prep_minutes", 0)

            restaurant_prep_minutes = max(
                restaurant_prep_minutes,
                prep_minutes,
            )

            items.append({
                "dish_id": dish["id"],
                "name": dish["name"],
                "price": dish["price"],
                "quantity": quantity,
                "subtotal": subtotal,
            })

        if not items:
            continue

        checkout_total += restaurant_total

        checkout_prep_minutes = max(
            checkout_prep_minutes,
            restaurant_prep_minutes,
        )

        checkout_restaurants.append({
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "items": items,
            "total": restaurant_total,
            "estimated_prep_minutes": restaurant_prep_minutes,
        })

    if not checkout_restaurants:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty",
        )

    if checkout_total > MAX_CHECKOUT_TOTAL:
        raise HTTPException(
            status_code=400,
            detail="Checkout exceeds ₹2,000. Please reduce your cart total.",
        )

    # Invalidate previous unused confirmations.
    database.order_confirmations.update_many(
        {
            "user_id": user_id,
            "used": False,
        },
        {
            "$set": {
                "invalidated": True,
            }
        },
    )

    confirmation_id = str(uuid4())
    checkout_id = f"TG-CHECKOUT-{uuid4().hex[:10].upper()}"

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(
        minutes=CONFIRMATION_EXPIRY_MINUTES
    )

    cart_snapshot = get_cart_snapshot(cart)

    database.order_confirmations.insert_one({
        "confirmation_id": confirmation_id,
        "checkout_id": checkout_id,
        "user_id": user_id,
        "restaurants": checkout_restaurants,
        "cart_snapshot": cart_snapshot,
        "total": checkout_total,
        "expires_at": expires_at,
        "used": False,
        "invalidated": False,
        "created_at": now,
    })

    return {
        "message": "Please review your complete order before confirming",
        "checkout_id": checkout_id,
        "confirmation_id": confirmation_id,
        "restaurant_count": len(checkout_restaurants),
        "restaurants": checkout_restaurants,
        "total": checkout_total,
        "estimated_prep_minutes": checkout_prep_minutes,
        "expires_at": expires_at.isoformat(),
        "requires_confirmation": True,
    }


def place_order(user: dict, confirmation_id: str):
    """Place independent orders for every restaurant in a checkout."""

    user_id = user["_id"]

    confirmation = database.order_confirmations.find_one({
        "confirmation_id": confirmation_id,
        "user_id": user_id,
        "used": False,
        "invalidated": {"$ne": True},
    })

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid, expired, invalidated or already used confirmation ID",
        )

    now = datetime.now(timezone.utc)
    expires_at = confirmation["expires_at"]

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now >= expires_at:
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Preview your order again.",
        )

    if confirmation["total"] > MAX_CHECKOUT_TOTAL:
        raise HTTPException(
            status_code=400,
            detail="Checkout exceeds ₹2,000. Please reduce your cart total.",
        )

    raw_cart = database.carts.find_one({
        "user_id": user_id,
    })

    if not raw_cart:
        raise HTTPException(
            status_code=400,
            detail="Cart not found. Please preview your order again.",
        )

    cart = normalize_cart(raw_cart)

    if get_cart_snapshot(cart) != confirmation["cart_snapshot"]:
        raise HTTPException(
            status_code=400,
            detail="Cart changed after preview. Please preview again.",
        )

    # Revalidate restaurants and dishes before placement.
    for restaurant_order in confirmation["restaurants"]:

        restaurant = database.restaurants.find_one({
            "id": restaurant_order["restaurant_id"],
        })

        if not restaurant or not restaurant.get("is_open", False):
            raise HTTPException(
                status_code=400,
                detail=f"{restaurant_order['restaurant_name']} is currently unavailable",
            )

        if restaurant["city"].lower() != user["city"].lower():
            raise HTTPException(
                status_code=403,
                detail="Restaurant is outside your registered city",
            )

        for confirmed_item in restaurant_order["items"]:

            dish = database.dishes.find_one({
                "id": confirmed_item["dish_id"],
                "restaurant_id": restaurant["id"],
            })

            if not dish:
                raise HTTPException(
                    status_code=400,
                    detail=f"{confirmed_item['name']} is no longer available",
                )

            validate_dish(user, dish)

            if dish["price"] != confirmed_item["price"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Price changed for {confirmed_item['name']}. Please preview again.",
                )

    # Atomically claim the confirmation to prevent duplicate checkout.
    claim = database.order_confirmations.update_one(
        {
            "confirmation_id": confirmation_id,
            "user_id": user_id,
            "used": False,
            "invalidated": {"$ne": True},
            "expires_at": {"$gt": now},
        },
        {
            "$set": {
                "used": True,
                "used_at": now,
            }
        },
    )

    if claim.modified_count != 1:
        raise HTTPException(
            status_code=400,
            detail="Confirmation invalid, expired or already used",
        )

    checkout_id = confirmation["checkout_id"]
    created_orders = []

    try:
        for restaurant_order in confirmation["restaurants"]:

            order_id = f"TG-{uuid4().hex[:10].upper()}"

            order = {
                "order_id": order_id,
                "checkout_id": checkout_id,
                "confirmation_id": confirmation_id,
                "user_id": user_id,
                "restaurant_id": restaurant_order["restaurant_id"],
                "restaurant_name": restaurant_order["restaurant_name"],
                "items": restaurant_order["items"],
                "total": restaurant_order["total"],
                "status": "PLACED",
                "created_at": now,
                "updated_at": now,
            }

            database.orders.insert_one(order)

            try:
                database.notifications.insert_one({
                    "user_id": user_id,
                    "order_id": order_id,
                    "type": "order_placed",
                    "message": (
                        f"Order {order_id} placed at {restaurant_order['restaurant_name']} "
                        f"for ₹{restaurant_order['total']:.2f}."
                    ),
                    "read": False,
                    "created_at": now,
                })
            except Exception:
                pass

            created_orders.append({
                "order_id": order_id,
                "restaurant_id": restaurant_order["restaurant_id"],
                "restaurant_name": restaurant_order["restaurant_name"],
                "total": restaurant_order["total"],
                "status": "PLACED",
            })

    except Exception:
        # Best-effort rollback if an order insertion fails.
        database.orders.delete_many({
            "checkout_id": checkout_id,
            "user_id": user_id,
        })

        database.order_confirmations.update_one(
            {
                "confirmation_id": confirmation_id,
                "user_id": user_id,
                "used": True,
            },
            {
                "$set": {
                    "used": False,
                },
                "$unset": {
                    "used_at": "",
                },
            },
        )

        raise HTTPException(
            status_code=500,
            detail="Checkout failed. Please try again.",
        )

    # Clear cart after all restaurant orders are created.
    database.carts.delete_one({
        "user_id": user_id,
    })

    return {
        "message": "All restaurant orders placed successfully!",
        "checkout_id": checkout_id,
        "restaurant_count": len(created_orders),
        "orders": created_orders,
        "total": confirmation["total"],
        "status": "PLACED",
    }


def track_order(user: dict, order_id: str):
    """Track one restaurant order independently."""

    order = database.orders.find_one({
        "order_id": order_id,
        "user_id": user["_id"],
    })

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    return {
        "message": "Order tracking information retrieved",
        "order_id": order["order_id"],
        "checkout_id": order.get("checkout_id"),
        "restaurant_name": order.get("restaurant_name"),
        "status": order["status"],
        "total": order["total"],
        "created_at": order["created_at"].isoformat(),
    }


def cancel_order(user: dict, order_id: str):
    """Cancel one restaurant order independently."""

    order = database.orders.find_one({
        "order_id": order_id,
        "user_id": user["_id"],
    })

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if order["status"] not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled while status is {order['status']}",
        )

    result = database.orders.update_one(
        {
            "_id": order["_id"],
            "status": order["status"],
        },
        {
            "$set": {
                "status": "CANCELLED",
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    if result.modified_count != 1:
        raise HTTPException(
            status_code=409,
            detail="Order status changed. Please try again.",
        )

    try:
        now = datetime.now(timezone.utc)
        restaurant_label = order.get("restaurant_name") or order.get("restaurant_id") or "the restaurant"
        database.notifications.insert_one({
            "user_id": user["_id"],
            "order_id": order_id,
            "type": "order_cancelled",
            "message": f"Order {order_id} at {restaurant_label} has been cancelled.",
            "read": False,
            "created_at": now,
        })
    except Exception:
        pass

    return {
        "message": "Restaurant order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED",
    }
