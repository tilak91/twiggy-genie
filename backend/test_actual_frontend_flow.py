#!/usr/bin/env python3
"""
Test the actual frontend /api/ai/chat flow to see what restaurants are being searched.
Add extra debug logging to trace the exact issue.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("\n" + "="*80)
print("TESTING ACTUAL FRONTEND FLOW")
print("="*80)

# Step 1: Create user
print("\n[STEP 1] Creating test user...")
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": "debug_veg@example.com",
        "name": "Debug Veg Tester",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 2000,
        "allergens": []
    },
    timeout=10
)

if user_response.status_code != 200:
    print(f"ERROR: {user_response.status_code}")
    print(user_response.text)
    exit(1)

token = user_response.json()["token"]
print(f"Token: {token[:20]}...")

# Step 2: Send the multi-dish request
print("\n[STEP 2] Sending multi-dish request...")
print("Request: Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart")

ai_response = requests.post(
    f"{BASE_URL}/api/ai/chat",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "message": "Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart",
        "latitude": 17.3850,
        "longitude": 78.4867
    },
    timeout=60
)

if ai_response.status_code != 200:
    print(f"ERROR: {ai_response.status_code}")
    print(ai_response.text)
    exit(1)

reply = ai_response.json().get("reply", "")
print(f"\nResponse received (length: {len(reply)} chars)")

# Step 3: Check cart
print("\n[STEP 3] Checking cart...")
cart_response = requests.get(
    f"{BASE_URL}/api/cart/view",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

if cart_response.status_code == 200:
    cart = cart_response.json()
    restaurants = cart.get("cart", {}).get("restaurants", [])
    print(f"Restaurants in cart: {len(restaurants)}")
    
    total_items = 0
    for r in restaurants:
        items = r.get("items", [])
        print(f"  {r.get('name', 'Unknown')}: {len(items)} items")
        for item in items:
            print(f"    - {item.get('name')} x{item.get('quantity')}")
            total_items += item.get('quantity', 0)
    
    print(f"Total items: {total_items}")
    
    if "Veg Dum Biryani" in str(cart):
        print("\nVeg Dum Biryani FOUND in cart")
    else:
        print("\nVeg Dum Biryani NOT in cart")
    
    if "Paneer Biryani" in str(cart):
        print("Paneer Biryani FOUND in cart")
    else:
        print("Paneer Biryani NOT in cart")

print("\n" + "="*80)
print("CHECK BACKEND LOGS FOR [DEBUG] OUTPUT")
print("="*80)
