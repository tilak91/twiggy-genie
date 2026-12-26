
import re
import logging
from math import radians, sin, cos, sqrt, atan2
from typing import Any

import httpx

from app.database.connection import database


logger = logging.getLogger(__name__)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
SEARCH_RADIUS_METERS = 8000
SEARCH_RADIUS_KM = SEARCH_RADIUS_METERS / 1000
REQUEST_TIMEOUT_SECONDS = 40
CITY_RECOMMENDATION_LIMIT = 5

# Menu-first search configuration
MENU_FIRST_MAX_CANDIDATES = 100  # Limit candidates to prevent memory issues
MENU_FIRST_DISTANCE_PRIORITY_KM = 15  # Prioritize restaurants within this distance


def calculate_distance_km(
    user_lat: float,
    user_lng: float,
    restaurant_lat: float,
    restaurant_lng: float,
) -> float:
    """Calculate straight-line distance using the Haversine formula."""

    earth_radius_km = 6371.0

    lat1 = radians(user_lat)
    lat2 = radians(restaurant_lat)

    delta_lat = radians(restaurant_lat - user_lat)
    delta_lng = radians(restaurant_lng - user_lng)

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin(delta_lng / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return round(earth_radius_km * c, 2)


def normalize_name(name: str) -> str:
    """Normalize names for exact restaurant matching."""

    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def get_city_restaurants(city: str) -> list[dict[str, Any]]:
    """Read restaurant records belonging to the authenticated user's city."""

    return list(
        database.restaurants.find(
            {
                "city": {
                    "$regex": f"^{re.escape(city.strip())}$",
                    "$options": "i",
                }
            },
            {"_id": 0},
        )
    )


def get_restaurant_id(
    restaurant: dict[str, Any],
) -> str | None:
    """Return the existing database restaurant identifier."""

    restaurant_id = (
        restaurant.get("id")
        or restaurant.get("restaurant_id")
    )

    return str(restaurant_id) if restaurant_id else None


def has_verified_menu(
    restaurant: dict[str, Any],
) -> bool:
    """Check whether the restaurant has actual stored menu dishes."""

    restaurant_id = get_restaurant_id(restaurant)

    if not restaurant_id:
        return False

    return database.dishes.count_documents(
        {"restaurant_id": restaurant_id},
        limit=1,
    ) > 0


def match_dataset_restaurant(
    osm_name: str,
    dataset_restaurants: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Match an OSM listing to an exact existing dataset name."""

    normalized_osm_name = normalize_name(osm_name)

    if not normalized_osm_name:
        return None

    for restaurant in dataset_restaurants:
        dataset_name = restaurant.get("name", "")

        if normalize_name(dataset_name) == normalized_osm_name:
            return restaurant

    return None


def build_overpass_query(
    latitude: float,
    longitude: float,
) -> str:
    """Build an OpenStreetMap nearby food-business query."""

    return f"""
    [out:json][timeout:35];
    (
      nwr(around:{SEARCH_RADIUS_METERS},{latitude},{longitude})
        ["amenity"~"^(restaurant|cafe|fast_food|food_court)$"];
    );
    out center tags;
    """


def extract_coordinates(
    element: dict[str, Any],
) -> tuple[float, float] | None:
    """Extract coordinates from OSM nodes, ways and relations."""

    if element.get("type") == "node":
        latitude = element.get("lat")
        longitude = element.get("lon")
    else:
        center = element.get("center", {})
        latitude = center.get("lat")
        longitude = center.get("lon")

    if latitude is None or longitude is None:
        return None

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return None

    if not -90 <= latitude <= 90:
        return None

    if not -180 <= longitude <= 180:
        return None

    return latitude, longitude


def search_openstreetmap(
    latitude: float,
    longitude: float,
) -> list[dict[str, Any]]:
    """Discover mapped food businesses around the user's GPS."""

    query = build_overpass_query(latitude, longitude)

    headers = {
        "User-Agent": "TwiggyGenie/1.0 (restaurant discovery application)",
        "Accept": "application/json",
    }

    with httpx.Client(
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers=headers,
    ) as client:

        response = client.post(
            OVERPASS_URL,
            data={"data": query},
        )

        response.raise_for_status()

        result = response.json()

    return result.get("elements", [])


def matches_cuisine(
    restaurant: dict[str, Any],
    cuisine: str | None,
) -> bool:
    """Apply a cuisine filter when one is requested."""

    if not cuisine:
        return True

    restaurant_cuisine = str(
        restaurant.get("cuisine", "")
    ).lower()

    return cuisine.lower() in restaurant_cuisine


def build_verified_restaurant(
    restaurant: dict[str, Any],
    latitude: float,
    longitude: float,
    location_type: str,
) -> dict[str, Any] | None:
    """Build a result using actual MongoDB restaurant information."""

    restaurant_lat = restaurant.get("lat")
    restaurant_lng = restaurant.get("lng")

    if restaurant_lat is None or restaurant_lng is None:
        return None

    try:
        restaurant_lat = float(restaurant_lat)
        restaurant_lng = float(restaurant_lng)
    except (TypeError, ValueError):
        return None

    if not -90 <= restaurant_lat <= 90:
        return None

    if not -180 <= restaurant_lng <= 180:
        return None

    distance = calculate_distance_km(
        latitude,
        longitude,
        restaurant_lat,
        restaurant_lng,
    )

    menu_available = has_verified_menu(restaurant)

    restaurant_id = get_restaurant_id(restaurant)

    return {
        **restaurant,
        "restaurant_id": restaurant_id,
        "source": "MongoDB",
        "location_type": location_type,
        "latitude": restaurant_lat,
        "longitude": restaurant_lng,
        "distance_km": distance,
        "has_local_menu": menu_available,
        "menu_source": (
            "MongoDB dataset"
            if menu_available
            else None
        ),
        "is_orderable": menu_available,
        "dataset_match": {
            "id": restaurant_id,
            "name": restaurant.get("name"),
        },
    }


def build_osm_restaurant(
    element: dict[str, Any],
    latitude: float,
    longitude: float,
    dataset_restaurants: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Build a discovery result without inventing business information."""

    tags = element.get("tags", {})
    name = tags.get("name")

    if not name:
        return None

    coordinates = extract_coordinates(element)

    if coordinates is None:
        return None

    restaurant_lat, restaurant_lng = coordinates

    distance = calculate_distance_km(
        latitude,
        longitude,
        restaurant_lat,
        restaurant_lng,
    )

    if distance > SEARCH_RADIUS_KM:
        return None

    dataset_match = match_dataset_restaurant(
        name,
        dataset_restaurants,
    )

    restaurant_id = (
        get_restaurant_id(dataset_match)
        if dataset_match
        else None
    )

    menu_available = (
        has_verified_menu(dataset_match)
        if dataset_match
        else False
    )

    return {
        "name": name,
        "restaurant_id": restaurant_id,
        "osm_id": f"{element.get('type')}/{element.get('id')}",
        "source": "OpenStreetMap",
        "location_type": "REAL_MAPPED_LOCATION",
        "latitude": restaurant_lat,
        "longitude": restaurant_lng,
        "distance_km": distance,
        "cuisine": tags.get("cuisine", "Not specified"),
        "amenity": tags.get("amenity", "restaurant"),
        "address": {
            key: value
            for key, value in tags.items()
            if key.startswith("addr:")
        },
        "phone": tags.get("phone"),
        "website": tags.get("website"),
        "opening_hours": tags.get("opening_hours"),
        "opening_status": "UNKNOWN",
        "has_local_menu": menu_available,
        "menu_source": (
            "MongoDB dataset"
            if menu_available
            else None
        ),
        "is_orderable": menu_available,
        "dataset_match": (
            {
                "id": restaurant_id,
                "name": dataset_match.get("name"),
            }
            if dataset_match
            else None
        ),
    }


def search_restaurants_by_menu(
    city: str,
    dish_names: list[str],
    latitude: float | None = None,
    longitude: float | None = None,
    veg_type: str | None = None,
    allergens: list[str] | None = None,
    budget: int | None = None,
    only_open: bool = False,
) -> list[dict[str, Any]]:
    """
    Menu-first search: Find restaurants in a city that have specific dishes,
    regardless of GPS-based distance filtering.
    
    This is more reliable for multi-dish ordering because it:
    1. Queries MongoDB for restaurants that HAVE the requested dishes
    2. Applies dietary filters (veg, allergen, budget)
    3. Ranks by relevance, distance, and rating
    4. Returns all matching restaurants, not limited by distance radius
    
    Args:
        city: User's city
        dish_names: List of exact dish names to search for
        latitude/longitude: Optional GPS coordinates for distance ranking
        veg_type: Filter by diet ("veg", "non_veg", "jain", etc.)
        allergens: List of allergen strings to exclude
        budget: Maximum price per dish
        only_open: Filter to only open restaurants
        
    Returns:
        List of matching restaurants with aggregated menu data
    """
    
    if not dish_names:
        return []
    
    # Build MongoDB query for dishes
    dish_query = {
        "name": {
            "$in": [re.compile(f"^{re.escape(name)}$", re.IGNORECASE) for name in dish_names]
        }
    }
    
    # Apply dietary filters matching the real MongoDB schema
    # (veg_type values: 'veg', 'egg', 'nonveg'; Jain is veg_type='veg' + jain_friendly=True)
    if veg_type == "veg":
        dish_query["veg_type"] = "veg"
    elif veg_type == "jain":
        dish_query["veg_type"] = "veg"
        dish_query["jain_friendly"] = True
    elif veg_type == "eggetarian":
        dish_query["veg_type"] = {"$ne": "nonveg"}

    if budget is not None:
        dish_query["price"] = {"$lte": budget}

    if allergens:
        # Exclude dishes containing ANY of the restricted allergens (case-insensitive)
        allergen_patterns = [
            re.compile(f"^{re.escape(str(allergen).strip())}$", re.IGNORECASE)
            for allergen in allergens
            if str(allergen).strip()
        ]
        if allergen_patterns:
            dish_query["allergens"] = {"$nin": allergen_patterns}
    
    # Find all dishes matching the criteria
    matching_dishes = list(database.dishes.find(dish_query, {"_id": 0}))
    
    if not matching_dishes:
        return []
    
    # Group by restaurant_id to find which restaurants have the dishes
    restaurant_ids = set()
    dishes_by_restaurant = {}
    
    for dish in matching_dishes:
        rest_id = dish.get("restaurant_id")
        if rest_id:
            restaurant_ids.add(rest_id)
            if rest_id not in dishes_by_restaurant:
                dishes_by_restaurant[rest_id] = []
            dishes_by_restaurant[rest_id].append(dish)
    
    if not restaurant_ids:
        return []
    
    # Get restaurant details from MongoDB
    city_restaurants = get_city_restaurants(city)
    restaurants_by_id = {
        get_restaurant_id(r): r for r in city_restaurants
    }
    
    # Build results for matching restaurants
    results = []
    
    for rest_id in restaurant_ids:
        if rest_id not in restaurants_by_id:
            continue
        
        restaurant = restaurants_by_id[rest_id]
        
        # Apply restaurant-level filters
        if only_open and restaurant.get("is_open") is not True:
            continue
        
        # Only include restaurants with verified menus
        if not has_verified_menu(restaurant):
            continue
        
        # Build result item
        item = dict(restaurant)
        item.update({
            "restaurant_id": rest_id,
            "source": "MongoDB",
            "has_local_menu": True,
            "is_orderable": True,
            "menu_source": "MongoDB dataset",
            "matching_dishes": len(dishes_by_restaurant.get(rest_id, [])),
        })
        
        # Add distance if GPS provided
        if latitude is not None and longitude is not None:
            rest_lat = restaurant.get("lat")
            rest_lng = restaurant.get("lng")
            if rest_lat is not None and rest_lng is not None:
                try:
                    rest_lat = float(rest_lat)
                    rest_lng = float(rest_lng)
                    distance = calculate_distance_km(latitude, longitude, rest_lat, rest_lng)
                    item["distance_km"] = distance
                    item["latitude"] = rest_lat
                    item["longitude"] = rest_lng
                except (TypeError, ValueError):
                    pass
        
        results.append(item)
    
    # Sort results: open restaurants first, then by distance (if available), then by rating
    results.sort(
        key=lambda r: (
            not r.get("is_open", False),  # Open restaurants first
            r.get("distance_km", float("inf")),  # Then by distance
            -(r.get("rating", 0) or 0),  # Then by rating (descending)
        )
    )
    
    # Limit to prevent memory issues
    return results[:MENU_FIRST_MAX_CANDIDATES]


def search_restaurants(
    city: str,
    cuisine: str | None = None,
    only_open: bool = True,
    latitude: float | None = None,
    longitude: float | None = None,
) -> list[dict[str, Any]]:
    """
    Combine nearby OpenStreetMap discoveries with verified MongoDB
    restaurants while preserving the existing dataset.

    OSM-only businesses remain discovery-only.
    MongoDB businesses are orderable only when actual dishes exist.
    """

    city_restaurants = get_city_restaurants(city)

    # Without GPS, return only actual city dataset records.
    if latitude is None and longitude is None:

        restaurants = []

        for restaurant in city_restaurants:

            if only_open and restaurant.get("is_open") is not True:
                continue

            if not matches_cuisine(restaurant, cuisine):
                continue

            item = dict(restaurant)

            menu_available = has_verified_menu(restaurant)

            updates: dict[str, Any] = {
                "restaurant_id": get_restaurant_id(restaurant),
                "source": "MongoDB",
                "location_type": "CITY_DATASET",
                "has_local_menu": menu_available,
                "menu_source": (
                    "MongoDB dataset"
                    if menu_available
                    else None
                ),
                "is_orderable": menu_available,
            }

            raw_lat = restaurant.get("lat")
            raw_lng = restaurant.get("lng")
            if raw_lat is not None and raw_lng is not None:
                try:
                    lat_f = float(raw_lat)
                    lng_f = float(raw_lng)
                    if -90 <= lat_f <= 90 and -180 <= lng_f <= 180:
                        updates["latitude"] = lat_f
                        updates["longitude"] = lng_f
                except (TypeError, ValueError):
                    pass

            item.update(updates)

            restaurants.append(item)

        restaurants.sort(
            key=lambda item: item.get("rating", 0) or 0,
            reverse=True,
        )

        return restaurants

    # Validate GPS coordinates.
    if latitude is None or longitude is None:
        raise ValueError(
            "Both latitude and longitude are required."
        )

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")

    # Search real mapped businesses.
    # OSM is optional. MongoDB search must continue if OSM fails.
    try:
        osm_elements = search_openstreetmap(
            latitude,
            longitude,
        )

    except httpx.HTTPError as error:
        logger.warning(
            "OpenStreetMap unavailable; continuing with MongoDB "
            "restaurant search: %s",
            error,
        )
        osm_elements = []

    except (ValueError, KeyError) as error:
        logger.warning(
            "Invalid OpenStreetMap response; continuing with "
            "MongoDB restaurant search: %s",
            error,
        )
        osm_elements = []

    results = []
    seen_osm_ids = set()
    seen_dataset_ids = set()

    # 1. Add real OSM discoveries.
    for element in osm_elements:

        item = build_osm_restaurant(
            element,
            latitude,
            longitude,
            city_restaurants,
        )

        if item is None:
            continue

        if cuisine:
            searchable_cuisine = (
                f"{item.get('cuisine', '')} "
                f"{item.get('amenity', '')}"
            ).lower()

            if cuisine.lower() not in searchable_cuisine:
                continue

        osm_id = item["osm_id"]

        if osm_id in seen_osm_ids:
            continue

        seen_osm_ids.add(osm_id)

        if item.get("restaurant_id"):
            seen_dataset_ids.add(item["restaurant_id"])

        results.append(item)

    # 2. Independently add nearby MongoDB restaurants.
    verified_nearby = []

    for restaurant in city_restaurants:

        if only_open and restaurant.get("is_open") is not True:
            continue

        if not matches_cuisine(restaurant, cuisine):
            continue

        restaurant_id = get_restaurant_id(restaurant)

        if not restaurant_id or restaurant_id in seen_dataset_ids:
            continue

        item = build_verified_restaurant(
            restaurant,
            latitude,
            longitude,
            "VERIFIED_DATASET_LOCATION",
        )

        if item is None:
            continue

        # IMPORTANT: Don't filter by distance if we have few nearby restaurants
        # This ensures multi-dish ordering works even if restaurants are slightly outside radius
        if item["distance_km"] > SEARCH_RADIUS_KM:
            # For multi-dish support, include restaurants up to 1.5x the radius
            # This prevents excluding restaurants with essential dishes
            if item["distance_km"] > (SEARCH_RADIUS_KM * 1.5):
                continue

        seen_dataset_ids.add(restaurant_id)
        verified_nearby.append(item)

    results.extend(verified_nearby)

    # 3. Prioritize orderable restaurants, then distance.
    results.sort(
        key=lambda item: (
            not item.get("is_orderable", False),
            item.get("distance_km", float("inf")),
        )
    )

    # 4. If no verified menu is nearby, add city-level alternatives.
    nearby_verified = [
        item for item in results
        if item.get("is_orderable") is True
    ]

    if not nearby_verified:

        city_recommendations = []

        for restaurant in city_restaurants:

            if only_open and restaurant.get("is_open") is not True:
                continue

            if not matches_cuisine(restaurant, cuisine):
                continue

            restaurant_id = get_restaurant_id(restaurant)

            if not restaurant_id or restaurant_id in seen_dataset_ids:
                continue

            item = build_verified_restaurant(
                restaurant,
                latitude,
                longitude,
                "CITY_DATASET_RECOMMENDATION",
            )

            if item is None:
                continue

            if not item["is_orderable"]:
                continue

            item["recommendation_note"] = (
                "Verified menu available, but this restaurant "
                "is outside the 8 km nearby search radius."
            )

            city_recommendations.append(item)

        city_recommendations.sort(
            key=lambda item: item["distance_km"]
        )

        results.extend(
            city_recommendations[:CITY_RECOMMENDATION_LIMIT]
        )

    return results
