
import json
from pathlib import Path

from app.database.connection import database


def find_dataset_file(filename: str) -> Path:
    """Find a dataset file inside the project's dataset folder."""

    project_root = Path(__file__).resolve().parents[3]
    dataset_folder = project_root / "dataset"

    matches = list(dataset_folder.rglob(filename))

    if not matches:
        raise FileNotFoundError(
            f"Could not find {filename} inside {dataset_folder}"
        )

    return matches[0]


def load_json(filename: str):
    file_path = find_dataset_file(filename)

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def import_dataset():
    print("Starting Twiggy Genie dataset import...")

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    print(f"Restaurants found: {len(restaurants)}")
    print(f"Dishes found: {len(dishes)}")

    # Validate dataset IDs before modifying MongoDB
    restaurant_ids = [item["id"] for item in restaurants]
    dish_ids = [item["id"] for item in dishes]

    if len(restaurant_ids) != len(set(restaurant_ids)):
        raise ValueError("Duplicate restaurant IDs found")

    if len(dish_ids) != len(set(dish_ids)):
        raise ValueError("Duplicate dish IDs found")

    valid_restaurant_ids = set(restaurant_ids)

    for dish in dishes:
        if dish["restaurant_id"] not in valid_restaurant_ids:
            raise ValueError(
                f"Dish {dish['id']} references an unknown restaurant"
            )

    # Replace existing dataset records
    database.restaurants.delete_many({})
    database.dishes.delete_many({})

    if restaurants:
        database.restaurants.insert_many(restaurants)

    if dishes:
        database.dishes.insert_many(dishes)

    # Create useful indexes
    database.restaurants.create_index("id", unique=True)
    database.restaurants.create_index("city")
    database.dishes.create_index("id", unique=True)
    database.dishes.create_index("restaurant_id")
    database.dishes.create_index("veg_type")

    print("\nDataset import completed!")
    print("MongoDB verification:")

    print(
        "Restaurants:",
        database.restaurants.count_documents({})
    )

    print(
        "Dishes:",
        database.dishes.count_documents({})
    )


if __name__ == "__main__":
    import_dataset()
