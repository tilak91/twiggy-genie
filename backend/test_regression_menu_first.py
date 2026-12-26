#!/usr/bin/env python3
"""
Final regression test for menu-first multi-dish ordering.
Tests actual frontend /api/ai/chat flow with Veg Dum Biryani and Paneer Biryani.
"""

import requests
import json
import sys

BASE_URL = "http://127.0.0.1:8000"

print("\n" + "="*80)
print("REGRESSION TEST: Menu-First Multi-Dish Ordering")
print("="*80)

# Step 1: Create user
print("\n[STEP 1] Creating test user...")
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": f"test_menu_first@example.com",
        "name": "Menu First Tester",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 2000,
        "allergens": []
    },
    timeout=15
)

if user_response.status_code != 200:
    print(f"ERROR: Failed to create user - {user_response.status_code}")
    sys.exit(1)

token = user_response.json()["token"]
print(f"SUCCESS: User created with token: {token[:30]}...\n")

# Step 2: Send multi-dish request
print("[STEP 2] Sending multi-dish request...")
print("Request: Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart")

try:
    ai_response = requests.post(
        f"{BASE_URL}/api/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart",
            "latitude": 17.3850,
            "longitude": 78.4867
        },
        timeout=120
    )
except requests.exceptions.Timeout:
    print(f"ERROR: Request timed out after 120 seconds")
    sys.exit(1)

if ai_response.status_code != 200:
    print(f"ERROR: Request failed - {ai_response.status_code}")
    print(ai_response.text)
    sys.exit(1)

reply = ai_response.json().get("reply", "")
print(f"\nResponse received:\n{reply}\n")

# Step 3: Verify cart
print("[STEP 3] Verifying cart contents...")
cart_response = requests.get(
    f"{BASE_URL}/api/cart/view",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

if cart_response.status_code != 200:
    print(f"ERROR: Failed to get cart - {cart_response.status_code}")
    sys.exit(1)

cart_data = cart_response.json()
restaurants = cart_data.get("cart", {}).get("restaurants", [])

print(f"Restaurants in cart: {len(restaurants)}")
print()

success = True
veg_dum_found = False
paneer_found = False
veg_dum_qty = 0
paneer_qty = 0

for r in restaurants:
    items = r.get("items", [])
    print(f"Restaurant: {r.get('name', 'Unknown')}")
    for item in items:
        dish_name = item.get("name", "")
        qty = item.get("quantity", 0)
        price = item.get("price", 0)
        print(f"  - {dish_name} x{qty} @ Rs.{price}")
        
        if "Veg Dum Biryani" in dish_name:
            veg_dum_found = True
            veg_dum_qty = qty
        if "Paneer Biryani" in dish_name:
            paneer_found = True
            paneer_qty = qty

print()

# Step 4: Verify results
print("[STEP 4] Verification Results:")
print("="*80)

checks = [
    ("Veg Dum Biryani found", veg_dum_found),
    ("Veg Dum Biryani quantity = 1", veg_dum_found and veg_dum_qty == 1),
    ("Paneer Biryani found", paneer_found),
    ("Paneer Biryani quantity = 2", paneer_found and paneer_qty == 2),
    ("Total items in cart = 3", veg_dum_qty + paneer_qty == 3),
    ("Order not placed (as expected)", "haven't placed an order" in reply.lower()),
]

for check_name, result in checks:
    status = "PASS" if result else "FAIL"
    print(f"  [{status}] {check_name}")
    if not result:
        success = False

print("="*80)

if success:
    print("\nRESULT: ALL TESTS PASSED - Menu-First Search Working!")
    sys.exit(0)
else:
    print("\nRESULT: SOME TESTS FAILED")
    sys.exit(1)
