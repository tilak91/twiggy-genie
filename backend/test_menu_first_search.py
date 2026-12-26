#!/usr/bin/env python3
"""Direct test of menu-first search functionality."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database.connection import database
from app.services.restaurant_service import search_restaurants_by_menu

print("\n" + "="*80)
print("TESTING MENU-FIRST SEARCH FUNCTIONALITY")
print("="*80)

# Test parameters (Hyderabad)
user_city = "Hyderabad"
user_lat = 17.3850
user_lng = 78.4867
user_diet = "veg"
requested_dishes = ["Veg Dum Biryani", "Paneer Biryani"]

print(f"\nSearching for:")
print(f"  City: {user_city}")
print(f"  Diet: {user_diet}")
print(f"  Dishes: {requested_dishes}")
print(f"  Coordinates: {user_lat}, {user_lng}")

# Call menu-first search
restaurants = search_restaurants_by_menu(
    city=user_city,
    dish_names=requested_dishes,
    latitude=user_lat,
    longitude=user_lng,
    veg_type=user_diet,
    allergens=[],
    budget=None,
    only_open=False,
)

print(f"\nFound {len(restaurants)} restaurants with requested dishes:")

for i, r in enumerate(restaurants, 1):
    name = r.get('name')
    rest_id = r.get('restaurant_id')
    distance = r.get('distance_km', 'N/A')
    matching = r.get('matching_dishes')
    is_open = r.get('is_open')
    
    print(f"{i}. {name} (ID: {rest_id})")
    if isinstance(distance, (int, float)):
        print(f"   Distance: {distance:.2f} km")
    else:
        print(f"   Distance: N/A")
    print(f"   Open: {is_open}")
    print(f"   Matching dishes: {matching}")

# Verify Masala Point 100 and Tiffin Express 76 are in the list
masala_found = any('Masala Point 100' in r.get('name', '') for r in restaurants)
tiffin_found = any('Tiffin Express 76' in r.get('name', '') for r in restaurants)

print(f"\n[VERIFICATION]")
print(f"Masala Point 100: {'FOUND' if masala_found else 'NOT FOUND'} ✓" if masala_found else f"Masala Point 100: NOT FOUND ✗")
print(f"Tiffin Express 76: {'FOUND' if tiffin_found else 'NOT FOUND'} ✓" if tiffin_found else f"Tiffin Express 76: NOT FOUND ✗")

# Now test that we can actually get dishes from the menu
if masala_found:
    print(f"\n[MENU TEST] Verifying menus...")
    for r in restaurants:
        if 'Masala Point 100' in r.get('name', ''):
            rest_id = r.get('restaurant_id')
            # Query dishes for this restaurant
            dishes = list(database.dishes.find(
                {"restaurant_id": rest_id, "name": {"$in": ["Veg Dum Biryani", "Paneer Biryani"]}},
                {"_id": 0}
            ))
            print(f"\nMasala Point 100 dishes:")
            for dish in dishes:
                print(f"  - {dish.get('name')} (ID: {dish.get('dish_id')})")

print("\n" + "="*80)
if masala_found and tiffin_found:
    print("SUCCESS: Both target restaurants found with menu-first search!")
else:
    print("FAILURE: Not all target restaurants found")
print("="*80)
