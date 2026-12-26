
import re
import logging

from mcp.server import MCPServer
from mcp.server.mcpserver.context import Context
from mcp.server.auth.settings import AuthSettings
from pydantic import AnyHttpUrl

from app.mcp.auth import (
    TwiggyTokenVerifier,
    get_authenticated_user,
)

from app.database.connection import database

from app.services.restaurant_service import (
    search_restaurants as search_restaurants_service,
)

from app.services.menu_service import (
    get_restaurant_menu,
    filter_menu_dishes,
)

from app.services.cart_service import (
    add_to_cart as add_to_cart_service,
    remove_from_cart as remove_from_cart_service,
    get_cart,
)

from app.services.order_service import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service,
)

logger = logging.getLogger(__name__)


# ==================================================
# MCP SERVER CONFIGURATION
# ==================================================

mcp_server = MCPServer(
    name="Twiggy Genie",
    version="1.0.0",
    token_verifier=TwiggyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("http://127.0.0.1:8000"),
        resource_server_url=AnyHttpUrl("http://127.0.0.1:8000/mcp"),
        required_scopes=["food:order"],
        scopes_supported=["food:order"],
        validate_token_resource=True,
    ),
)


# ==================================================
# 1. SEARCH RESTAURANTS
# ==================================================

@mcp_server.tool()
def search_restaurants(
    ctx: Context,
    cuisine: str | None = None,
    only_open: bool = True,
    user_latitude: float | None = None,
    user_longitude: float | None = None,
) -> dict:
    """
    Discover genuine nearby food businesses using OpenStreetMap
    when GPS coordinates are available.

    Without GPS, search the authenticated user's MongoDB city records.
    """

    user = get_authenticated_user(ctx)

    if (user_latitude is None) != (user_longitude is None):
        return {
            "error": (
                "Both latitude and longitude are required "
                "for nearby restaurant discovery."
            )
        }

    if user_latitude is not None and user_longitude is not None:

        if not -90 <= user_latitude <= 90:
            return {
                "error": "Invalid latitude. Must be between -90 and 90."
            }

        if not -180 <= user_longitude <= 180:
            return {
                "error": "Invalid longitude. Must be between -180 and 180."
            }

    try:
        restaurants = search_restaurants_service(
            city=user["city"],
            cuisine=cuisine,
            only_open=only_open,
            latitude=user_latitude,
            longitude=user_longitude,
        )

    except RuntimeError as error:
        return {
            "error": str(error),
            "search_type": (
                "nearby_openstreetmap"
                if user_latitude is not None
                else "city_dataset"
            ),
            "restaurants": [],
        }

    except ValueError as error:
        logger.warning(f"Search validation error: {str(error)}")
        return {
            "error": "Invalid search parameters provided",
            "restaurants": [],
        }

    if user_latitude is not None:
        return {
            "count": len(restaurants),
            "search_type": "nearby_openstreetmap",
            "location_source": "OpenStreetMap",
            "radius_km": 8,
            "distance_type": "straight_line",
            "opening_status_note": (
                "Opening status is not live-verified. "
                "Check individual business information."
            ),
            "menu_note": (
                "Only restaurants matched to the MongoDB dataset "
                "have local menu and ordering support."
            ),
            "restaurants": restaurants,
        }

    return {
        "count": len(restaurants),
        "search_type": "city_dataset",
        "location_source": "MongoDB",
        "restaurants": restaurants,
    }


# ==================================================
# 2. GET MENU
# ==================================================

@mcp_server.tool()
def get_menu(
    restaurant_id: str,
    ctx: Context,
) -> dict:
    """
    Retrieve a menu only for a restaurant existing in MongoDB.

    External OpenStreetMap-only listings cannot be ordered.
    
    Args:
        restaurant_id: The exact ID of the restaurant (from search_restaurants)
    """
    
    # Validate arguments
    if not isinstance(restaurant_id, str) or not restaurant_id.strip():
        return {
            "error": "restaurant_id must be a non-empty string",
            "orderable": False,
        }

    user = get_authenticated_user(ctx)

    # Verify that the restaurant ID belongs to the existing dataset.
    dataset_restaurant = database.restaurants.find_one(
        {
            "$or": [
                {"id": restaurant_id.strip()},
                {"restaurant_id": restaurant_id.strip()},
            ],
            "city": {
                "$regex": f"^{re.escape(user['city'])}$",
                "$options": "i",
            },
        },
        {"_id": 0},
    )

    if dataset_restaurant is None:
        return {
            "error": (
                "This restaurant does not have a verified local menu "
                "in Twiggy Genie's dataset. Menu browsing and ordering "
                "are unavailable for this listing."
            ),
            "restaurant_id": restaurant_id,
            "orderable": False,
        }

    menu = get_restaurant_menu(restaurant_id.strip())

    if menu is None:
        return {
            "error": "Restaurant menu not found.",
            "orderable": False,
        }

    if menu["restaurant"]["city"].lower() != user["city"].lower():
        return {
            "error": "Restaurant is outside your registered city.",
            "orderable": False,
        }

    filtered_dishes = filter_menu_dishes(
        dishes=menu["dishes"],
        diet=user.get("diet"),
        allergens=user.get("allergens", []),
        max_price=user.get("budget"),
    )

    return {
        "restaurant": menu["restaurant"],
        "total_dish_count": menu["dish_count"],
        "matching_dish_count": len(filtered_dishes),
        "dishes": filtered_dishes,
        "orderable": True,
        "filters_applied": {
            "diet": user.get("diet"),
            "allergens": user.get("allergens", []),
            "maximum_price": user.get("budget"),
        },
    }


# ==================================================
# 3. ADD TO CART
# ==================================================

@mcp_server.tool()
def add_to_cart(
    dish_id: str,
    ctx: Context,
    quantity: int = 1,
) -> dict:
    """
    Add ONE specific dish to the authenticated user's cart.
    
    Args:
        dish_id: Exact dish ID from get_menu
        quantity: Quantity to add (1-50)
    """
    
    # Validate arguments
    if not isinstance(dish_id, str) or not dish_id.strip():
        return {"error": "dish_id must be a non-empty string"}

    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return {"error": "quantity must be an integer"}

    if quantity < 1 or quantity > 50:
        return {"error": "quantity must be between 1 and 50"}

    user = get_authenticated_user(ctx)

    result = add_to_cart_service(
        user=user,
        dish_id=dish_id.strip(),
        quantity=quantity,
    )

    if result is None:
        return {
            "error": "Unable to retrieve the updated cart."
        }

    return result


# ==================================================
# 4. REMOVE FROM CART
# ==================================================

@mcp_server.tool()
def remove_from_cart(
    dish_id: str,
    ctx: Context,
    quantity: int | None = None,
) -> dict:
    """Remove a dish or reduce its quantity from the cart."""

    if not isinstance(dish_id, str) or not dish_id.strip():
        return {"error": "dish_id must be a non-empty string"}

    if quantity is not None and (isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1 or quantity > 50):
        return {"error": "quantity must be an integer between 1 and 50"}

    user = get_authenticated_user(ctx)

    result = remove_from_cart_service(
        user_id=user["_id"],
        dish_id=dish_id.strip(),
        quantity=quantity,
    )

    if result is None:
        return {
            "error": "Unable to update the cart."
        }

    return result


# ==================================================
# 5. VIEW CART
# ==================================================

@mcp_server.tool()
def view_cart(ctx: Context) -> dict:
    """View all restaurants and dishes in the user's cart."""

    user = get_authenticated_user(ctx)

    cart = get_cart(user["_id"])

    if not cart:
        return {
            "message": "Your cart is empty",
            "restaurant_count": 0,
            "total": 0,
            "cart": None,
        }

    saved_cart = database.carts.find_one(
        {"user_id": user["_id"]},
        {"_id": 0, "user_id": 0},
    )

    if saved_cart is None:
        return {
            "message": "Your cart is empty",
            "restaurant_count": 0,
            "total": 0,
            "cart": None,
        }

    restaurants = saved_cart.get("restaurants", [])

    return {
        "message": "Multi-restaurant cart retrieved successfully",
        "restaurant_count": len(restaurants),
        "total": saved_cart.get("total", 0),
        "cart": saved_cart,
    }


# ==================================================
# 6. PREVIEW ORDER
# ==================================================

@mcp_server.tool()
def preview_order(ctx: Context) -> dict:
    """Preview all restaurant orders and generate checkout confirmation."""

    user = get_authenticated_user(ctx)

    return preview_order_service(user=user)


# ==================================================
# 7. PLACE ORDER
# ==================================================

@mcp_server.tool()
def place_order(
    confirmation_id: str,
    ctx: Context,
) -> dict:
    """Confirm checkout and create separate orders for each restaurant."""

    user = get_authenticated_user(ctx)

    return place_order_service(
        user=user,
        confirmation_id=confirmation_id,
    )


# ==================================================
# 8. TRACK ORDER
# ==================================================

@mcp_server.tool()
def track_order(
    order_id: str,
    ctx: Context,
) -> dict:
    """Track an individual restaurant order."""

    if not isinstance(order_id, str) or not order_id.strip():
        return {"error": "order_id must be a non-empty string"}

    user = get_authenticated_user(ctx)

    return track_order_service(
        user=user,
        order_id=order_id.strip(),
    )


# ==================================================
# 9. CANCEL ORDER
# ==================================================

@mcp_server.tool()
def cancel_order(
    order_id: str,
    ctx: Context,
) -> dict:
    """Cancel an eligible individual restaurant order."""

    if not isinstance(order_id, str) or not order_id.strip():
        return {"error": "order_id must be a non-empty string"}

    user = get_authenticated_user(ctx)

    return cancel_order_service(
        user=user,
        order_id=order_id.strip(),
    )

