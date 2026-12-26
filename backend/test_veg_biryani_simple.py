#!/usr/bin/env python3
"""Simple test to trigger AI ordering with debug logs visible."""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("=" * 70)
print("SIMPLE VEGETARIAN BIRYANI TEST WITH DEBUG LOGS")
print("=" * 70)

# Step 1: Create test user
print("\n[STEP 1] Creating vegetarian test user...")
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": "veg_test@example.com",
        "name": "Vegetarian Tester",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 1000,
        "allergens": []
    },
    timeout=10
)

if user_response.status_code != 200:
    print(f"ERROR: Failed to create user - {user_response.status_code}")
    print(user_response.text)
    exit(1)

token = user_response.json()["token"]
print(f"[OK] Token: {token[:20]}...")

# Step 2: Verify profile
print("\n[STEP 2] Verifying user profile...")
profile_response = requests.get(
    f"{BASE_URL}/api/me",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

if profile_response.status_code == 200:
    profile = profile_response.json()
    print(f"[OK] Diet: {profile.get('diet')}")
    print(f"[OK] City: {profile.get('city')}")
else:
    print(f"ERROR: Could not verify profile - {profile_response.status_code}")

# Step 3: Send multi-dish request
print("\n[STEP 3] Sending multi-dish request...")
print("[INFO] Look for [DEBUG] logs in backend terminal output")
print()

test_message = "Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart"
print(f"[REQUEST] {test_message}\n")

ai_response = requests.post(
    f"{BASE_URL}/api/ai/chat",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "message": test_message,
        "latitude": 17.3850,
        "longitude": 78.4867
    },
    timeout=60
)

if ai_response.status_code != 200:
    print(f"ERROR: Request failed - {ai_response.status_code}")
    print(ai_response.text)
    exit(1)

reply = ai_response.json().get("reply", "")
print("[RESPONSE]")
print(reply)

# Step 4: Check cart
print("\n[STEP 4] Checking final cart...")
cart_response = requests.get(
    f"{BASE_URL}/api/cart/view",
    headers={"Authorization": f"Bearer {token}"},
    timeout=10
)

if cart_response.status_code == 200:
    cart = cart_response.json()
    restaurants = cart.get("cart", {}).get("restaurants", [])
    total_items = sum(len(r.get("items", [])) for r in restaurants)
    print(f"[CART] {len(restaurants)} restaurants, {total_items} total items")
    
    for r in restaurants:
        print(f"  - {r.get('name')} ({len(r.get('items', []))} items)")
        for item in r.get("items", []):
            print(f"      - {item.get('name')} x{item.get('quantity')}")
else:
    print(f"Could not check cart - {cart_response.status_code}")

print("\n" + "=" * 70)
print("TEST COMPLETE - CHECK BACKEND LOGS FOR [DEBUG] OUTPUT")
print("=" * 70)
