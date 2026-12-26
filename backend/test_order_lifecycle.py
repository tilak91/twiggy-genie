
import requests
import time

BASE_URL = "http://127.0.0.1:8000"

# Generate fresh user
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

# Add dish
response = requests.post(
    f"{BASE_URL}/api/cart/add",
    headers=headers,
    json={
        "dish_id": "D1438",
        "quantity": 1
    }
)

response.raise_for_status()

# Preview order
response = requests.post(
    f"{BASE_URL}/api/orders/preview",
    headers=headers
)

response.raise_for_status()
confirmation_id = response.json()["confirmation_id"]

# Place order
response = requests.post(
    f"{BASE_URL}/api/orders/place",
    headers=headers,
    json={"confirmation_id": confirmation_id}
)

response.raise_for_status()
order_id = response.json()["order_id"]

print("\nOrder created:", order_id)

# Monitor lifecycle
print("\nMonitoring order lifecycle...\n")

previous_status = None

for attempt in range(25):
    response = requests.get(
        f"{BASE_URL}/api/orders/track/{order_id}",
        headers=headers
    )

    response.raise_for_status()
    status = response.json()["status"]

    if status != previous_status:
        print(f"Order status: {status}")
        previous_status = status

    if status == "DELIVERED":
        print("\nSUCCESS: Order lifecycle completed!")
        break

    time.sleep(10)

else:
    print("\nOrder has not reached DELIVERED yet.")
