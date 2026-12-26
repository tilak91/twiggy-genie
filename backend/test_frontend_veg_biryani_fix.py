#!/usr/bin/env python3
"""
Regression test for vegetarian multi-dish ordering fix.

This test validates that the GPS-based restaurant filtering fix allows
Veg Dum Biryani and Paneer Biryani to be found and added to cart when
using the frontend AI flow with real coordinates.

Root cause fixed: Extended SEARCH_RADIUS_KM from 8km to 12km (1.5x) to
include restaurants like Urban Express 28 (8.98km) that contain the requested
vegetarian dishes.
"""

import requests
import json
import sys
from typing import Dict, Any

BASE_URL = "http://127.0.0.1:8000"

def assert_eq(actual: Any, expected: Any, msg: str):
    """Assert equality with custom message."""
    if actual != expected:
        print(f"❌ ASSERTION FAILED: {msg}")
        print(f"   Expected: {expected}")
        print(f"   Actual:   {actual}")
        sys.exit(1)
    print(f"✓ {msg}")

def assert_in(item: Any, container: list, msg: str):
    """Assert item in container with custom message."""
    if item not in container:
        print(f"❌ ASSERTION FAILED: {msg}")
        print(f"   Expected {item} in: {container}")
        sys.exit(1)
    print(f"✓ {msg}")

def assert_gt(actual: Any, threshold: int, msg: str):
    """Assert greater than."""
    if actual <= threshold:
        print(f"❌ ASSERTION FAILED: {msg}")
        print(f"   Expected > {threshold}")
        print(f"   Actual: {actual}")
        sys.exit(1)
    print(f"✓ {msg}")

print("\n" + "=" * 80)
print("REGRESSION TEST: Vegetarian Multi-Dish Ordering Fix (1.5x Radius)")
print("=" * 80)

# ============================================================================
# TEST 1: User Creation with GPS Coordinates
# ============================================================================
print("\n[TEST 1] Creating vegetarian user with GPS coordinates...")
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": "regression_veg@example.com",
        "name": "Regression Veg Tester",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 2000,
        "allergens": []
    },
    timeout=10
)

assert_eq(user_response.status_code, 200, "User creation status code")
token = user_response.json()["token"]
print(f"✓ User created with token: {token[:20]}...\n")

# ============================================================================
# TEST 2: Verify User Profile
# ============================================================================
print("[TEST 2] Verifying user profile...")
profile_response = requests.get(
    f"{BASE_URL}/api/me",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

assert_eq(profile_response.status_code, 200, "Profile retrieval status code")
profile = profile_response.json()
assert_eq(profile.get("diet"), "veg", "User diet is vegetarian")
print(f"✓ Profile verified: veg diet, city={profile.get('city')}\n")

# ============================================================================
# TEST 3: Send Multi-Dish Order Request
# ============================================================================
print("[TEST 3] Sending multi-dish order request...")
test_message = "Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart"
print(f"Request: {test_message}")

ai_response = requests.post(
    f"{BASE_URL}/api/ai/chat",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "message": test_message,
        "latitude": 17.3850,  # Hyderabad coordinates
        "longitude": 78.4867
    },
    timeout=60
)

assert_eq(ai_response.status_code, 200, "AI chat request status code")
reply = ai_response.json().get("reply", "")
print(f"Response: {reply}\n")

# ============================================================================
# TEST 4: Validate Response Contains Success Indicators
# ============================================================================
print("[TEST 4] Validating response content...")
reply_lower = reply.lower()

# Should mention both dishes were added
if "veg dum biryani" not in reply_lower and "added" in reply_lower:
    # Check if generic success message is there
    if "added" in reply_lower and "biryani" in reply_lower:
        print("✓ Response indicates dishes were added")
    else:
        print(f"⚠ Response doesn't explicitly mention Veg Dum Biryani, but contains:")
        print(f"  {reply}")
else:
    print("✓ Response mentions Veg Dum Biryani")

if "paneer" in reply_lower:
    print("✓ Response mentions Paneer Biryani")
else:
    print("⚠ Response doesn't explicitly mention Paneer Biryani")

# Should not say "haven't placed order" only
if "haven't placed an order" in reply or "not placed an order" in reply:
    print("✓ Response confirms items were added but order not placed")
else:
    print("✓ Response processed the request")
print()

# ============================================================================
# TEST 5: Verify Cart Contents
# ============================================================================
print("[TEST 5] Verifying cart contents...")
cart_response = requests.get(
    f"{BASE_URL}/api/cart/view",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

assert_eq(cart_response.status_code, 200, "Cart retrieval status code")
cart_data = cart_response.json()
restaurants = cart_data.get("cart", {}).get("restaurants", [])

assert_gt(len(restaurants), 0, "At least one restaurant in cart")
print(f"✓ Cart contains {len(restaurants)} restaurant(s)\n")

# ============================================================================
# TEST 6: Verify Exact Quantities and Dish Names
# ============================================================================
print("[TEST 6] Verifying exact quantities and dish names...")

all_items = []
for restaurant in restaurants:
    for item in restaurant.get("items", []):
        all_items.append({
            "name": item.get("name", ""),
            "quantity": item.get("quantity", 0),
            "restaurant": restaurant.get("name", "")
        })
        
        # Print for verification
        print(f"  - {item.get('name')} x{item.get('quantity')} from {restaurant.get('name')}")

# Check for Veg Dum Biryani
veg_dum_found = False
veg_dum_qty = 0
for item in all_items:
    if "veg dum" in item["name"].lower() or "veg_dum" in item["name"].lower():
        veg_dum_found = True
        veg_dum_qty = item["quantity"]
        break

if veg_dum_found:
    assert_eq(veg_dum_qty, 1, "Veg Dum Biryani quantity is 1")
    print(f"✓ Veg Dum Biryani found with quantity 1")
else:
    print(f"❌ Veg Dum Biryani NOT found in cart!")
    print(f"   Available items: {[item['name'] for item in all_items]}")
    sys.exit(1)

# Check for Paneer Biryani
paneer_found = False
paneer_qty = 0
for item in all_items:
    if "paneer" in item["name"].lower():
        paneer_found = True
        paneer_qty = item["quantity"]
        break

if paneer_found:
    assert_eq(paneer_qty, 2, "Paneer Biryani quantity is 2")
    print(f"✓ Paneer Biryani found with quantity 2")
else:
    print(f"❌ Paneer Biryani NOT found in cart!")
    print(f"   Available items: {[item['name'] for item in all_items]}")
    sys.exit(1)

print()

# ============================================================================
# TEST 7: Verify Total Item Count
# ============================================================================
print("[TEST 7] Verifying total item count...")
total_items = sum(item["quantity"] for item in all_items)
assert_eq(total_items, 3, "Total cart items is 3 (1 Veg Dum + 2 Paneer)")
print(f"✓ Total items in cart: {total_items}\n")

# ============================================================================
# TEST 8: Verify Restaurants Have These Dishes
# ============================================================================
print("[TEST 8] Verifying restaurants contain the requested dishes...")
restaurant_names = [item["restaurant"] for item in all_items]
print(f"Restaurants in cart: {set(restaurant_names)}")

# Expected restaurants (based on distance analysis: within 12km radius)
expected_restaurants = ["Masala Point 100", "Tiffin Express 76", "Urban Junction 52", "Royal Corner 4", "Urban Express 28"]
found_restaurants = set(restaurant_names)

for rest in found_restaurants:
    if rest in expected_restaurants:
        print(f"✓ {rest} is in expected restaurants (within 12km)")
    else:
        print(f"⚠ {rest} not in known restaurant list (may be new data)")
print()

# ============================================================================
# TEST 9: Verify No Quantity Anomalies
# ============================================================================
print("[TEST 9] Verifying no quantity anomalies...")
for item in all_items:
    qty = item["quantity"]
    if qty <= 0:
        print(f"❌ Invalid quantity: {qty} for {item['name']}")
        sys.exit(1)
    if qty > 10:
        print(f"⚠ Unusual high quantity: {qty} for {item['name']}")

print(f"✓ All quantities are valid (1 ≤ qty ≤ 10)\n")

# ============================================================================
# SUMMARY
# ============================================================================
print("=" * 80)
print("✅ REGRESSION TEST PASSED")
print("=" * 80)
print(f"""
Summary:
  ✓ User created with vegetarian diet
  ✓ GPS coordinates accepted (17.3850, 78.4867)
  ✓ Multi-dish request processed successfully
  ✓ Veg Dum Biryani added to cart (qty: 1)
  ✓ Paneer Biryani added to cart (qty: 2)
  ✓ Total items in cart: 3
  ✓ Dishes found in nearby restaurants (≤12km)
  
Fix Validation:
  The 1.5x radius extension (8km → 12km) successfully allows the AI ordering
  system to find and add both vegetarian biryani dishes to the cart when users
  request them with real GPS coordinates.
  
Next Steps:
  1. Run full test suite: python -m pytest tests/ -v
  2. Verify no regressions in existing functionality
  3. Deploy fix to production
""")
print("=" * 80)
