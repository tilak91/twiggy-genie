
import requests
from uuid import uuid4

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 15


def run_invalid_confirmation_test():
    print("\n========== INVALID CONFIRMATION TEST ==========")

    try:
        # 1. Generate a fresh user token
        response = requests.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500
            },
            timeout=TIMEOUT
        )

        response.raise_for_status()
        token = response.json()["token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        print("\n[PASS] 1. User token generated successfully")

        # 2. Add a dish to the cart
        response = requests.post(
            f"{BASE_URL}/api/cart/add",
            headers=headers,
            json={
                "dish_id": "D1438",
                "quantity": 1
            },
            timeout=TIMEOUT
        )

        response.raise_for_status()

        print("\n[PASS] 2. Dish added to cart")

        # 3. Generate a random confirmation ID
        fake_confirmation_id = str(uuid4())

        print("\n3. Fake confirmation ID:", fake_confirmation_id)

        # 4. Attempt to place an order using the fake ID
        response = requests.post(
            f"{BASE_URL}/api/orders/place",
            headers=headers,
            json={
                "confirmation_id": fake_confirmation_id
            },
            timeout=TIMEOUT
        )

        print("\n4. INVALID CONFIRMATION RESPONSE")
        print("HTTP Status:", response.status_code)
        print("Response:", response.text)

        # 5. Verify rejection
        if response.status_code == 400:
            print("\n[PASS] Random confirmation ID was rejected!")
        else:
            print("\n[FAIL] Unexpected response:", response.status_code)

        print("\n========== TEST COMPLETED ==========")

    except requests.exceptions.RequestException as error:
        print("\n[ERROR] API request failed:", error)


if __name__ == "__main__":
    run_invalid_confirmation_test()
