
import requests

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 15


def run_missing_confirmation_test():
    print("\n========== MISSING CONFIRMATION TEST ==========")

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
        print(response.json())

        # 3. Attempt to place an order without a confirmation ID
        response = requests.post(
            f"{BASE_URL}/api/orders/place",
            headers=headers,
            json={},
            timeout=TIMEOUT
        )

        print("\n3. MISSING CONFIRMATION RESPONSE")
        print("HTTP Status:", response.status_code)
        print("Response:", response.text)

        # 4. Verify that the order was rejected
        if response.status_code in (400, 422):
            print("\n[PASS] Order rejected without confirmation ID!")
        else:
            print("\n[FAIL] Order was not rejected as expected.")

        print("\n========== TEST COMPLETED ==========")

    except requests.exceptions.RequestException as error:
        print("\n[ERROR] API request failed:", error)

    except (KeyError, ValueError) as error:
        print("\n[ERROR] Unexpected API response:", error)


if __name__ == "__main__":
    run_missing_confirmation_test()
