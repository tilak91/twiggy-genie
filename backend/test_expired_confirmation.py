
import requests
from datetime import datetime, timedelta, timezone

from app.database.connection import database

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 15


def run_expired_confirmation_test():
    print("\n========== EXPIRED CONFIRMATION TEST ==========")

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

        # 3. Generate an order preview
        response = requests.post(
            f"{BASE_URL}/api/orders/preview",
            headers=headers,
            timeout=TIMEOUT
        )

        response.raise_for_status()

        preview = response.json()
        confirmation_id = preview.get("confirmation_id")

        if not confirmation_id:
            raise ValueError("Confirmation ID missing from preview")

        print("\n[PASS] 3. Order preview generated")
        print("Confirmation ID:", confirmation_id)
        print("Original expiry:", preview["expires_at"])

        # 4. Force confirmation expiry in MongoDB
        result = database.order_confirmations.update_one(
            {"confirmation_id": confirmation_id},
            {
                "$set": {
                    "expires_at": datetime.now(timezone.utc)
                    - timedelta(minutes=1)
                }
            }
        )

        if result.modified_count != 1:
            raise RuntimeError("Could not update confirmation expiry")

        print("\n[PASS] 4. Confirmation expiry moved into the past")

        # 5. Attempt placing the order with expired confirmation
        response = requests.post(
            f"{BASE_URL}/api/orders/place",
            headers=headers,
            json={
                "confirmation_id": confirmation_id
            },
            timeout=TIMEOUT
        )

        print("\n5. EXPIRED CONFIRMATION RESPONSE")
        print("HTTP Status:", response.status_code)
        print("Response:", response.text)

        # 6. Verify rejection
        if (
            response.status_code == 400
            and "expired" in response.text.lower()
        ):
            print("\n[PASS] Expired confirmation ID was rejected!")
        else:
            print("\n[FAIL] Expired confirmation was not rejected as expected.")

        print("\n========== TEST COMPLETED ==========")

    except requests.exceptions.RequestException as error:
        print("\n[ERROR] API request failed:", error)

    except (KeyError, ValueError, RuntimeError) as error:
        print("\n[ERROR]", error)


if __name__ == "__main__":
    run_expired_confirmation_test()
