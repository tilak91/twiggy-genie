from app.database.connection import database
from collections import Counter
import re


def get_recommendations(user_id: str, limit: int = 5) -> list[dict]:
    """
    Generate dish recommendations based on user profile and history.
    
    Scoring logic:
    1. User's dietary profile (veg/jain/allergens)
    2. Previous order history (dishes they've ordered before)
    3. Cuisine preferences (inferred from history)
    4. Budget constraint
    5. Restaurant availability in user's city
    
    Returns: List of dish objects with reason (why recommended)
    Never fabricates data - only returns actual MongoDB dishes
    """
    
    # Fetch user profile
    user = database.users.find_one({"_id": user_id})
    if not user:
        return []
    
    user_city = user.get("city", "").lower()
    user_diet = user.get("diet", "nonveg")
    user_allergens = {str(a).strip().lower() for a in user.get("allergens", [])}
    user_budget = user.get("budget", float('inf'))
    
    # Fetch user's order history to infer preferences
    user_orders = list(
        database.orders.find({
            "user_id": user_id,
        })
    )
    
    # Extract dishes from order history
    ordered_dish_ids = set()
    cuisine_counts = Counter()
    restaurant_ids = set()
    
    for order in user_orders:
        if order.get("restaurants"):
            for restaurant_order in order.get("restaurants", []):
                rest_id = restaurant_order.get("restaurant_id")
                if rest_id:
                    restaurant_ids.add(rest_id)
                    restaurant = database.restaurants.find_one({"id": rest_id})
                    if restaurant:
                        c = restaurant.get("cuisine")
                        if isinstance(c, str) and c.strip():
                            cuisine_counts[c.strip().lower()] += 1
                        for cuisine in restaurant.get("cuisines", []):
                            cuisine_counts[str(cuisine).lower()] += 1
                for item in restaurant_order.get("items", []):
                    dish_id = item.get("dish_id")
                    if dish_id:
                        ordered_dish_ids.add(dish_id)
        else:
            rest_id = order.get("restaurant_id")
            if rest_id:
                restaurant_ids.add(rest_id)
                restaurant = database.restaurants.find_one({"id": rest_id})
                if restaurant:
                    c = restaurant.get("cuisine")
                    if isinstance(c, str) and c.strip():
                        cuisine_counts[c.strip().lower()] += 1
            for item in order.get("items", []):
                dish_id = item.get("dish_id")
                if dish_id:
                    ordered_dish_ids.add(dish_id)
    
    # Get top cuisines user has ordered from
    top_cuisines = {c for c, _ in cuisine_counts.most_common(3)}
    
    # Find candidates: dishes matching dietary profile and not allergens
    # Query restaurants in user's city (regex-escaped)
    restaurants_in_city = list(
        database.restaurants.find({
            "city": {"$regex": f"^{re.escape(user_city)}$", "$options": "i"},
        })
    )
    
    if not restaurants_in_city:
        return []
    
    restaurant_ids_in_city = {r["id"] for r in restaurants_in_city}
    
    # Collect all dishes from restaurants in user's city
    all_dishes = list(
        database.dishes.find({
            "restaurant_id": {"$in": list(restaurant_ids_in_city)},
        })
    )
    
    # Score and filter dishes
    scored_dishes = []
    
    for dish in all_dishes:
        # Skip if already ordered
        dish_key = dish.get("id") or dish.get("dish_id") or dish.get("_id")
        if dish_key in ordered_dish_ids or dish.get("_id") in ordered_dish_ids:
            continue
        
        # Check dietary constraints
        veg_type = str(dish.get("veg_type", "")).lower()
        
        # Dietary filtering
        if user_diet == "veg" and veg_type != "veg":
            continue
        if user_diet == "jain" and (veg_type != "veg" or not dish.get("jain_friendly", False)):
            continue
        if user_diet == "eggetarian" and veg_type == "nonveg":
            continue
        
        # Check allergens
        dish_allergens = {str(a).strip().lower() for a in dish.get("allergens", [])}
        if user_allergens.intersection(dish_allergens):
            continue
        
        # Check price within budget
        price = dish.get("price", 0)
        if price > user_budget:
            continue
        
        # Calculate score
        score = 0
        reason_parts = []
        
        # Score 1: If in user's preferred cuisines
        dish_cuisine = str(dish.get("cuisine", "")).lower()
        if dish_cuisine in top_cuisines:
            score += 30
            reason_parts.append(f"You love {dish_cuisine}")
        
        # Score 2: Price score (lower is better, up to 20 points)
        if price < user_budget * 0.5:
            score += 20
            reason_parts.append("Great price")
        elif price < user_budget * 0.8:
            score += 15
        else:
            score += 10
        
        # Score 3: Popular dishes (based on rating/orders if available)
        rating = dish.get("rating", 0)
        if rating >= 4.5:
            score += 25
            reason_parts.append("Highly rated")
        elif rating >= 4.0:
            score += 15
        elif rating >= 3.5:
            score += 10
        
        # Score 4: Restaurant proximity to user (if available)
        restaurant = database.restaurants.find_one({
            "id": dish.get("restaurant_id"),
        })
        if restaurant:
            if restaurant.get("id") in restaurant_ids:
                score += 15
                reason_parts.append("From your favorite restaurant")
        
        scored_dishes.append({
            "dish": dish,
            "score": score,
            "reason": " • ".join(reason_parts) if reason_parts else "Popular dish",
        })
    
    # Sort by score descending and get top results
    scored_dishes.sort(key=lambda x: x["score"], reverse=True)
    
    # Format response - only return actual data from MongoDB
    result = []
    for item in scored_dishes[:limit]:
        dish = item["dish"]
        restaurant = database.restaurants.find_one({
            "id": dish.get("restaurant_id"),
        })
        
        result.append({
            "dish_id": str(dish.get("id") or dish.get("dish_id") or dish.get("_id", "")),
            "name": dish.get("name", ""),
            "description": dish.get("description", ""),
            "price": dish.get("price", 0),
            "rating": dish.get("rating", 0),
            "cuisine": dish.get("cuisine") or (restaurant.get("cuisine", "") if restaurant else ""),
            "veg_type": dish.get("veg_type", ""),
            "restaurant_id": dish.get("restaurant_id", ""),
            "restaurant_name": restaurant.get("name", "") if restaurant else "",
            "reason": item["reason"],
            "score": item["score"],
        })
    
    return result
