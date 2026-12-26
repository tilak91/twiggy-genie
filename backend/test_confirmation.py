
import requests

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 15


def run_confirmation_test():
    print("\n========== TWIGGY GENIE CONFIRMATION TEST ==========")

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

        # 3. Preview the order
        response = requests.post(
            f"{BASE_URL}/api/orders/preview",
            headers=headers,
            timeout=TIMEOUT
        )

        response.raise_for_status()

        preview = response.json()
        confirmation_id = preview.get("confirmation_id")

        if not confirmation_id:
            raise ValueError("Preview did not return a confirmation ID")

        print("\n[PASS] 3. Order preview generated")
        print(preview)

        print("\nConfirmation ID:", confirmation_id)

        # 4. Remove the dish from the cart
        response = requests.delete(
            f"{BASE_URL}/api/cart/remove",
            headers=headers,
            json={
                "dish_id": "D1438"
            },
            timeout=TIMEOUT
        )

        response.raise_for_status()

        print("\n[PASS] 4. Dish removed from cart")
        print(response.json())

        # 5. Try placing an order with the old confirmation ID
        response = requests.post(
            f"{BASE_URL}/api/orders/place",
            headers=headers,
            json={
                "confirmation_id": confirmation_id
            },
            timeout=TIMEOUT
        )

        print("\n5. OLD CONFIRMATION RESPONSE")
        print("HTTP Status:", response.status_code)
        print("Response:", response.text)

        if response.status_code == 400:
            print("\n[PASS] Old confirmation ID was rejected!")
        else:
            print("\n[FAIL] Expected HTTP 400, received:",
                  response.status_code)

        print("\n========== TEST COMPLETED ==========")

    except requests.exceptions.RequestException as error:
        print("\n[ERROR] API request failed:", error)

    except (KeyError, ValueError) as error:
        print("\n[ERROR] Unexpected API response:", error)


if __name__ == "__main__":
    run_confirmation_test()
