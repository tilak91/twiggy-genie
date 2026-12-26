
from app.database.connection import database


def get_restaurant_menu(restaurant_id: str):
    # Check whether the restaurant exists
    restaurant = database.restaurants.find_one(
        {"id": restaurant_id},
        {"_id": 0}
    )

    if not restaurant:
        return None

    # Retrieve actual dishes from MongoDB
    dishes = list(
        database.dishes.find(
            {"restaurant_id": restaurant_id},
            {"_id": 0}
        ).sort("rating", -1)
    )

    return {
        "restaurant": restaurant,
        "dish_count": len(dishes),
        "dishes": dishes,
    }


def filter_menu_dishes(
    dishes: list,
    diet: str | None = None,
    jain_only: bool = False,
    allergens: list | None = None,
    max_price: float | None = None,
):
    """
    Filter actual MongoDB menu records.
    Never generate or modify dish information.
    """

    filtered_dishes = []

    restricted_allergens = {
        str(item).strip().lower()
        for item in (allergens or [])
    }

    for dish in dishes:

        # 1. Dietary filtering
        veg_type = str(dish.get("veg_type", "")).lower()

        if diet == "veg" and veg_type != "veg":
            continue

        if diet == "jain":
            if veg_type != "veg":
                continue

            if dish.get("jain_friendly") is not True:
                continue

        if diet == "eggetarian" and veg_type == "nonveg":
            continue

        # 2. Allergen filtering
        dish_allergens = {
            str(item).strip().lower()
            for item in dish.get("allergens", [])
        }

        if restricted_allergens.intersection(dish_allergens):
            continue

        # 3. Budget filtering
        if max_price is not None:
            price = dish.get("price")

            if not isinstance(price, (int, float)):
                continue

            if price > max_price:
                continue

        # Preserve the original database record
        filtered_dishes.append(dish)

    return filtered_dishes
