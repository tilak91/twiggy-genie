#!/usr/bin/env python3
"""Simple test for dietary restriction handling."""

import requests

BASE_URL = "http://127.0.0.1:8000"

print("\nTest: Vegetarian user requesting Chicken and Mutton Biryani")
print("="*80)

# Create user
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": "simple_diet_test@example.com",
        "name": "Diet Tester",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 2000,
        "allergens": []
    },
    timeout=15
)

token = user_response.json()["token"]
print(f"User created: {token[:30]}...\n")

# Request chicken and mutton
response = requests.post(
    f"{BASE_URL}/api/ai/chat",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "message": "Genie, add one Chicken Biryani and two Mutton Biryani to my cart",
        "latitude": 17.3850,
        "longitude": 78.4867
    },
    timeout=120
)

reply = response.json()["reply"]
print("Response:")
print(reply)
print()

# Check for expected content
if "diet" in reply.lower() or "not suitable" in reply.lower():
    print("SUCCESS: Response mentions dietary restriction")
else:
    print("FAIL: Response does not mention dietary restriction")

if "unavailable" in reply.lower() and "diet" not in reply.lower():
    print("FAIL: Response says 'unavailable' instead of dietary reason")
else:
    print("SUCCESS: Response does not use misleading 'unavailable' language")

if "haven't added" in reply.lower():
    print("SUCCESS: Response indicates no items were added")
else:
    print("FAIL: Response does not confirm no items added")
