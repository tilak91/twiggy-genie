
import requests

BASE_URL = "http://127.0.0.1:8000"

print("\n========== ORDER PLACEMENT TEST ==========")

# 1. Generate a fresh user token
response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "diet": "veg",
        "allergens": [],
        "city": "Hyderabad",
        "budget": 500
    }
)

response.raise_for_status()
token = response.json()["token"]

headers = {
    "Authorization": f"Bearer {token}"
}

print("\n1. USER TOKEN: SUCCESS")

# 2. Add dish to cart
response = requests.post(
    f"{BASE_URL}/api/cart/add",
    headers=headers,
    json={
        "dish_id": "D1438",
        "quantity": 1
    }
)

print("\n2. ADD TO CART:", response.status_code)
response.raise_for_status()

# 3. Preview order
response = requests.post(
    f"{BASE_URL}/api/orders/preview",
    headers=headers
)

print("\n3. PREVIEW ORDER:", response.status_code)
response.raise_for_status()

confirmation_id = response.json()["confirmation_id"]

print("Confirmation ID:", confirmation_id)
print("Order total: ₹", response.json()["total"])

# 4. Place order with fresh confirmation
response = requests.post(
    f"{BASE_URL}/api/orders/place",
    headers=headers,
    json={
        "confirmation_id": confirmation_id
    }
)

print("\n4. PLACE ORDER:", response.status_code)
print(response.text)

if response.status_code != 200:
    print("\nFAILED: Order placement did not succeed.")
    raise SystemExit(1)

order_id = response.json()["order_id"]

print("\nORDER ID:", order_id)

# 5. Track the created order
response = requests.get(
    f"{BASE_URL}/api/orders/track/{order_id}",
    headers=headers
)

print("\n5. TRACK ORDER:", response.status_code)
print(response.text)

# 6. Try reusing the same confirmation ID
response = requests.post(
    f"{BASE_URL}/api/orders/place",
    headers=headers,
    json={
        "confirmation_id": confirmation_id
    }
)

print("\n6. DUPLICATE CONFIRMATION TEST:", response.status_code)
print(response.text)

if response.status_code == 400:
    print("\nSUCCESS: Duplicate order prevented!")
else:
    print("\nFAILED: Duplicate confirmation was not rejected.")

print("\n========== TEST COMPLETED ==========")
