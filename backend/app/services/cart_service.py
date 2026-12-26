
from fastapi import HTTPException

from app.database.connection import database


def invalidate_pending_confirmations(user_id: str):
    """Invalidate unused order previews whenever the cart changes."""
    database.order_confirmations.update_many(
        {
            "user_id": user_id,
            "used": False,
        },
        {
            "$set": {"invalidated": True}
        }
    )


def calculate_cart_total(restaurants: list) -> float:
    """Calculate the combined subtotal across all restaurants."""
    return round(
        sum(
            restaurant["total"]
            for restaurant in restaurants
        ),
        2
    )


def calculate_restaurant_total(items: list) -> float:
    """Calculate a restaurant's item subtotal."""
    return round(
        sum(
            item["price"] * item["quantity"]
            for item in items
        ),
        2
    )


def normalize_cart(cart: dict) -> dict:
    """
    Convert an older single-restaurant cart into the new
    multi-restaurant cart structure.
    """
    if "restaurants" in cart:
        return cart

    if cart.get("restaurant_id") and cart.get("items"):
        cart["restaurants"] = [
            {
                "restaurant_id": cart["restaurant_id"],
                "restaurant_name": "",
                "items": cart["items"],
                "total": calculate_restaurant_total(cart["items"]),
            }
        ]
    else:
        cart["restaurants"] = []

    cart["total"] = calculate_cart_total(cart["restaurants"])

    return cart


def save_cart(user_id: str, cart: dict):
    """Save the new cart structure and remove legacy fields."""
    cart["total"] = calculate_cart_total(cart["restaurants"])

    database.carts.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "restaurants": cart["restaurants"],
                "total": cart["total"],
            },
            "$unset": {
                "restaurant_id": "",
                "items": "",
            },
        },
        upsert=True,
    )


def get_cart(user_id: str):
    """Retrieve and migrate a user's cart if necessary."""
    cart = database.carts.find_one({"user_id": user_id}, {"_id": 0})

    if not cart:
        return None

    cart = normalize_cart(cart)

    # Persist migrated carts into the new format.
    if "restaurant_id" in cart or "items" in cart:
        save_cart(user_id, cart)

    return cart


def add_to_cart(user: dict, dish_id: str, quantity: int = 1):
    """Add a dish to the appropriate restaurant in a multi-restaurant cart."""

    # Validate quantity
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1 or quantity > 50:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be an integer between 1 and 50"
        )
    
    # Validate and fetch the dish
    dish = database.dishes.find_one({"id": dish_id})

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")
    
    # Validate that the restaurant for this dish exists
    restaurant = database.restaurants.find_one(
        {"id": dish["restaurant_id"]}
    )

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Verify the user is in the same city
    if restaurant["city"].lower() != user["city"].lower():
        raise HTTPException(
            status_code=403,
            detail="Restaurant is outside your registered city"
        )

    # Verify the restaurant is open
    if not restaurant.get("is_open", False):
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    # Dietary restrictions
    diet = user["diet"]
    veg_type = str(dish.get("veg_type", "")).lower()

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="Only vegetarian dishes are allowed"
        )

    if diet == "jain" and (
        veg_type != "veg"
        or not dish.get("jain_friendly", False)
    ):
        raise HTTPException(
            status_code=400,
            detail="Dish is not Jain-friendly"
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed"
        )

    # Allergen restrictions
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
            detail="Dish contains an allergen from your profile"
        )

    user_id = user["_id"]

    cart = get_cart(user_id)

    if not cart:
        cart = {
            "user_id": user_id,
            "restaurants": [],
            "total": 0,
        }

    restaurants_in_cart = cart["restaurants"]

    # Find the restaurant's existing section.
    restaurant_cart = next(
        (
            r for r in restaurants_in_cart
            if r["restaurant_id"] == restaurant["id"]
        ),
        None
    )

    # Create a new restaurant section when necessary.
    if not restaurant_cart:
        restaurant_cart = {
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "items": [],
            "total": 0,
        }

        restaurants_in_cart.append(restaurant_cart)

    # Add or increase the dish quantity.
    existing_item = next(
        (
            item for item in restaurant_cart["items"]
            if item["dish_id"] == dish_id
        ),
        None
    )

    if existing_item:
        existing_item["quantity"] += quantity
    else:
        restaurant_cart["items"].append({
            "dish_id": dish_id,
            "name": dish["name"],
            "price": dish["price"],
            "quantity": quantity,
        })

    restaurant_cart["total"] = calculate_restaurant_total(
        restaurant_cart["items"]
    )

    save_cart(user_id, cart)

    invalidate_pending_confirmations(user_id)

    return get_cart(user_id)


def remove_from_cart(
    user_id: str,
    dish_id: str,
    quantity: int | None = None,
):
    """
    Remove a dish from the multi-restaurant cart.

    If quantity is provided, reduce that many units.
    Otherwise, remove the complete dish.
    """

    cart = get_cart(user_id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    item_found = False

    for restaurant_cart in cart["restaurants"]:

        item = next(
            (
                item for item in restaurant_cart["items"]
                if item["dish_id"] == dish_id
            ),
            None
        )

        if not item:
            continue

        item_found = True

        if quantity is not None:

            if quantity < 1:
                raise HTTPException(
                    status_code=400,
                    detail="Quantity to remove must be at least 1"
                )

            if quantity > item["quantity"]:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot remove more items than currently in the cart"
                )

            item["quantity"] -= quantity

            if item["quantity"] == 0:
                restaurant_cart["items"].remove(item)

        else:
            restaurant_cart["items"].remove(item)

        break

    if not item_found:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in cart"
        )

    # Remove restaurant sections that have no items.
    cart["restaurants"] = [
        r for r in cart["restaurants"]
        if r["items"]
    ]

    invalidate_pending_confirmations(user_id)

    if not cart["restaurants"]:
        database.carts.delete_one({"user_id": user_id})
        return {"message": "Cart is now empty"}

    for restaurant_cart in cart["restaurants"]:
        restaurant_cart["total"] = calculate_restaurant_total(
            restaurant_cart["items"]
        )

    save_cart(user_id, cart)

    return get_cart(user_id)
