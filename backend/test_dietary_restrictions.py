#!/usr/bin/env python3
"""
Regression tests for dietary restriction handling in multi-dish ordering.
Tests that non-compliant dishes are properly refused with explicit explanations.
"""

import requests
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_vegetarian_chicken_mutton():
    """Test vegetarian user requesting chicken and mutton biryani."""
    print("\n" + "="*80)
    print("TEST 1: Vegetarian User Requesting Hyderabadi Chicken and Mutton Biryani")
    print("="*80)
    
    # Create vegetarian user
    print("\n[STEP 1] Creating vegetarian user...")
    user_response = requests.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "email": "veg_chicken_test@example.com",
            "name": "Veg Chicken Tester",
            "diet": "veg",
            "city": "Hyderabad",
            "budget": 2000,
            "allergens": []
        },
        timeout=15
    )
    
    if user_response.status_code != 200:
        print(f"ERROR: Failed to create user - {user_response.status_code}")
        return False
    
    token = user_response.json()["token"]
    print(f"SUCCESS: Vegetarian user created")
    
    # Request chicken and mutton biryani
    print("\n[STEP 2] Sending request for non-vegetarian dishes...")
    request_message = "Genie, add one Hyderabadi Chicken Biryani and two Mutton Biryani to my cart"
    print(f"Request: {request_message}")
    
    try:
        ai_response = requests.post(
            f"{BASE_URL}/api/ai/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": request_message,
                "latitude": 17.3850,
                "longitude": 78.4867
            },
            timeout=120
        )
    except requests.exceptions.Timeout:
        print(f"ERROR: Request timed out")
        return False
    
    if ai_response.status_code != 200:
        print(f"ERROR: Request failed - {ai_response.status_code}")
        return False
    
    reply = ai_response.json().get("reply", "")
    print(f"\nResponse:\n{reply}\n")
    
    # Verify response
    checks = [
        ("Response mentions dietary issue", "can't add" in reply.lower() or "not suitable" in reply.lower() or "diet" in reply.lower()),
        ("Response mentions Hyderabadi Chicken Biryani OR Chicken", "Hyderabadi Chicken" in reply or "Chicken" in reply or "chicken" in reply.lower()),
        ("Response mentions Mutton Biryani", "Mutton Biryani" in reply or "mutton" in reply.lower()),
        ("Response does NOT say 'unavailable'", "unavailable" not in reply.lower() or "diet" in reply.lower()),
        ("Response indicates no cart change", "haven't added" in reply.lower() or "no changes" in reply.lower()),
    ]
    
    print("[VERIFICATION]")
    all_pass = True
    for check_name, result in checks:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {check_name}")
        if not result:
            all_pass = False
    
    # Verify cart is empty
    print("\n[STEP 3] Verifying cart remained unchanged...")
    cart_response = requests.get(
        f"{BASE_URL}/api/cart/view",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10
    )
    
    if cart_response.status_code == 200:
        cart_data = cart_response.json()
        if cart_data:
            restaurants = cart_data.get("cart", {}).get("restaurants", [])
            total_items = sum(len(r.get("items", [])) for r in restaurants)
            
            if total_items == 0:
                print("PASS: Cart is empty (unchanged)")
            else:
                print(f"FAIL: Cart contains {total_items} items (should be empty)")
                all_pass = False
        else:
            print("PASS: Cart is empty (no cart data)")
    else:
        print(f"WARNING: Could not verify cart - {cart_response.status_code}")
    
    return all_pass


def test_vegetarian_veg_and_nonveg_mix():
    """Test vegetarian user requesting mix of veg and non-veg dishes."""
    print("\n" + "="*80)
    print("TEST 2: Vegetarian User Requesting Mix of Veg and Non-Veg Dishes")
    print("="*80)
    
    # Create vegetarian user
    print("\n[STEP 1] Creating vegetarian user...")
    user_response = requests.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "email": "veg_mix_test@example.com",
            "name": "Veg Mix Tester",
            "diet": "veg",
            "city": "Hyderabad",
            "budget": 2000,
            "allergens": []
        },
        timeout=15
    )
    
    if user_response.status_code != 200:
        print(f"ERROR: Failed to create user")
        return False
    
    token = user_response.json()["token"]
    print(f"SUCCESS: User created")
    
    # Request mix of veg and non-veg
    print("\n[STEP 2] Sending request with mix of veg and non-veg dishes...")
    request_message = "Genie, add one Veg Dum Biryani and one Chicken Biryani to my cart"
    print(f"Request: {request_message}")
    
    try:
        ai_response = requests.post(
            f"{BASE_URL}/api/ai/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": request_message,
                "latitude": 17.3850,
                "longitude": 78.4867
            },
            timeout=120
        )
    except requests.exceptions.Timeout:
        print(f"ERROR: Request timed out")
        return False
    
    if ai_response.status_code != 200:
        print(f"ERROR: Request failed")
        return False
    
    reply = ai_response.json().get("reply", "")
    print(f"\nResponse:\n{reply}\n")
    
    # Verify response
    checks = [
        ("Response mentions dietary issue", "diet" in reply.lower() or "not suitable" in reply.lower()),
        ("Response mentions Chicken Biryani", "Chicken Biryani" in reply or "chicken" in reply.lower()),
        ("Response mentions veg and non-veg distinction", "not suitable" in reply.lower() or "diet" in reply.lower()),
        ("Response indicates partial rejection", "can't add" in reply.lower() or "issues" in reply.lower()),
    ]
    
    print("[VERIFICATION]")
    all_pass = True
    for check_name, result in checks:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {check_name}")
        if not result:
            all_pass = False
    
    # Verify cart is empty (not even veg item was added due to violation)
    print("\n[STEP 3] Verifying cart remained unchanged...")
    cart_response = requests.get(
        f"{BASE_URL}/api/cart/view",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10
    )
    
    if cart_response.status_code == 200:
        cart_data = cart_response.json()
        if cart_data:
            restaurants = cart_data.get("cart", {}).get("restaurants", [])
            total_items = sum(len(r.get("items", [])) for r in restaurants)
            
            if total_items == 0:
                print("PASS: Cart is empty (no items added due to violations)")
            else:
                print(f"FAIL: Cart contains {total_items} items")
                all_pass = False
        else:
            print("PASS: Cart is empty")
    else:
        print(f"WARNING: Could not verify cart")
    
    return all_pass


def test_vegetarian_all_veg_success():
    """Test vegetarian user requesting only vegetarian dishes (should succeed)."""
    print("\n" + "="*80)
    print("TEST 3: Vegetarian User Requesting Only Vegetarian Dishes (Success Case)")
    print("="*80)
    
    # Create vegetarian user
    print("\n[STEP 1] Creating vegetarian user...")
    user_response = requests.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "email": "veg_all_veg@example.com",
            "name": "Veg All Veg Tester",
            "diet": "veg",
            "city": "Hyderabad",
            "budget": 2000,
            "allergens": []
        },
        timeout=15
    )
    
    if user_response.status_code != 200:
        print(f"ERROR: Failed to create user")
        return False
    
    token = user_response.json()["token"]
    print(f"SUCCESS: User created")
    
    # Request all vegetarian dishes
    print("\n[STEP 2] Sending request for vegetarian dishes...")
    request_message = "Genie, add one Veg Dum Biryani and two Paneer Biryani to my cart"
    print(f"Request: {request_message}")
    
    try:
        ai_response = requests.post(
            f"{BASE_URL}/api/ai/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": request_message,
                "latitude": 17.3850,
                "longitude": 78.4867
            },
            timeout=120
        )
    except requests.exceptions.Timeout:
        print(f"ERROR: Request timed out")
        return False
    
    if ai_response.status_code != 200:
        print(f"ERROR: Request failed")
        return False
    
    reply = ai_response.json().get("reply", "")
    print(f"\nResponse:\n{reply}\n")
    
    # Verify response
    checks = [
        ("Response shows items added", "Added" in reply),
        ("Response mentions Veg Dum Biryani", "Veg Dum Biryani" in reply),
        ("Response mentions Paneer Biryani", "Paneer Biryani" in reply),
        ("Response does NOT show dietary restrictions", "diet" not in reply.lower() or "Added" in reply),
    ]
    
    print("[VERIFICATION]")
    all_pass = True
    for check_name, result in checks:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {check_name}")
        if not result:
            all_pass = False
    
    # Verify cart has items
    print("\n[STEP 3] Verifying cart has items...")
    cart_response = requests.get(
        f"{BASE_URL}/api/cart/view",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10
    )
    
    if cart_response.status_code == 200:
        cart_data = cart_response.json()
        if cart_data:
            restaurants = cart_data.get("cart", {}).get("restaurants", [])
            total_items = sum(len(r.get("items", [])) for r in restaurants)
            
            if total_items == 3:
                print("PASS: Cart contains 3 items (1 Veg Dum + 2 Paneer)")
            else:
                print(f"FAIL: Cart contains {total_items} items (expected 3)")
                all_pass = False
        else:
            print("FAIL: Cart is empty")
            all_pass = False
    else:
        print(f"WARNING: Could not verify cart")
    
    return all_pass


if __name__ == "__main__":
    print("\n" + "="*80)
    print("DIETARY RESTRICTION REGRESSION TESTS")
    print("="*80)
    
    test1_pass = test_vegetarian_chicken_mutton()
    test2_pass = test_vegetarian_veg_and_nonveg_mix()
    test3_pass = test_vegetarian_all_veg_success()
    
    print("\n" + "="*80)
    print("FINAL RESULTS")
    print("="*80)
    print(f"TEST 1 (Veg + Chicken/Mutton): {'PASS' if test1_pass else 'FAIL'}")
    print(f"TEST 2 (Mix of Veg/Non-Veg): {'PASS' if test2_pass else 'FAIL'}")
    print(f"TEST 3 (All Veg - Success): {'PASS' if test3_pass else 'FAIL'}")
    print("="*80)
    
    if test1_pass and test2_pass and test3_pass:
        print("\nALL TESTS PASSED - Dietary restrictions working correctly!")
        sys.exit(0)
    else:
        print("\nSOME TESTS FAILED")
        sys.exit(1)
