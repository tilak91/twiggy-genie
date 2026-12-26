
from app.services.menu_service import (
    get_restaurant_menu,
    filter_menu_dishes
)


def main():
    restaurant_id = "R058"

    # Fetch actual menu from MongoDB
    menu = get_restaurant_menu(restaurant_id)

    if not menu:
        print("Restaurant not found!")
        return

    # Apply vegetarian and ₹300 budget filters
    filtered = filter_menu_dishes(
        dishes=menu["dishes"],
        diet="veg",
        max_price=300
    )

    print("\nRESTAURANT:", menu["restaurant"]["name"])
    print("TOTAL MENU DISHES:", menu["dish_count"])
    print("FILTERED DISHES:", len(filtered))

    print("\nFILTERED MENU:")
    for dish in filtered:
        print(
            dish.get("id"),
            "|",
            dish.get("name"),
            "| ₹",
            dish.get("price"),
            "| Jain:",
            dish.get("jain_friendly"),
            "| Allergens:",
            dish.get("allergens")
        )


if __name__ == "__main__":
    main()
