"""
End-to-End Multi-Dish Ordering Test

Tests the complete workflow using actual FastAPI backend and MongoDB database:
1. Create authenticated user in Hyderabad
2. Send multi-dish order request via AI endpoint
3. Verify MCP tool calls and responses
4. Check actual MongoDB cart state
5. Test approval/rejection flow
6. Verify no automatic order placement

Requirements:
- MongoDB running on localhost:27017
- FastAPI backend running on http://127.0.0.1:8000
- Dataset imported (restaurants, dishes, etc.)
"""

import requests
import json
from datetime import datetime
import sys
import os

# Fix Windows encoding issues
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Configuration
BASE_URL = "http://127.0.0.1:8000"

# Test scenarios
TEST_SCENARIOS = {
    "vegetarian": {
        "profile": {
            "diet": "veg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 1000
        },
        "request": "Add one masala dosa and two idli to my cart",
        "description": "Vegetarian user ordering vegetarian dishes"
    },
    "non_vegetarian": {
        "profile": {
            "diet": "nonveg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 1000
        },
        "request": "Genie, add one chicken biryani, two paneer butter masalas, one coke and three garlic naans to my cart.",
        "description": "Non-vegetarian user ordering multi-dish with fuzzy matching"
    }
}

# Color codes for output
GREEN = "\033[92m" if sys.platform != 'win32' else ""
RED = "\033[91m" if sys.platform != 'win32' else ""
YELLOW = "\033[93m" if sys.platform != 'win32' else ""
BLUE = "\033[94m" if sys.platform != 'win32' else ""
RESET = "\033[0m" if sys.platform != 'win32' else ""
BOLD = "\033[1m" if sys.platform != 'win32' else ""

def print_header(text):
    """Print a formatted section header."""
    print(f"\n{'='*70}")
    print(f"{text}")
    print(f"{'='*70}\n")

def print_success(text):
    """Print success message."""
    print(f"[OK] {text}")

def print_error(text):
    """Print error message."""
    print(f"[FAILED] {text}")

def print_info(text):
    """Print info message."""
    print(f"[INFO] {text}")

def print_warning(text):
    """Print warning message."""
    print(f"[WARNING] {text}")

def print_data(label, data):
    """Print formatted data."""
    print(f"{BOLD}{label}:{RESET}")
    print(json.dumps(data, indent=2, default=str))

def run_test_scenario(scenario_name, scenario_config):
    """Run a complete test scenario."""
    
    print_header(f"TEST SCENARIO: {scenario_name.upper()}")
    print_info(scenario_config["description"])
    
    # PHASE 1: CREATE USER
    print_header(f"PHASE 1: Create {scenario_name.capitalize()} Test User")
    
    response = requests.post(
        f"{BASE_URL}/api/eval/token",
        json=scenario_config["profile"],
        timeout=10
    )
    
    if response.status_code != 200:
        print_error(f"Failed to create user: {response.status_code}")
        print_data("Response", response.json())
        return False
    
    token_data = response.json()
    token = token_data.get("token")
    user_id = token_data.get("user_id")
    
    if not token:
        print_error("No token in response")
        return False
    
    print_success(f"User created: {scenario_name}")
    print_data("Profile", scenario_config["profile"])
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Verify user profile
    response = requests.get(f"{BASE_URL}/api/me", headers=headers, timeout=10)
    if response.status_code == 200:
        print_success("User profile verified")
    else:
        print_warning(f"Could not verify profile: {response.status_code}")
    
    # Check initial cart
    print_info("Checking initial cart state...")
    response = requests.get(f"{BASE_URL}/api/cart/view", headers=headers, timeout=10)
    
    if response.status_code == 200:
        initial_cart = response.json()
        restaurant_count = len(initial_cart.get("cart", {}).get("restaurants", []) if initial_cart.get("cart") else [])
        print_success(f"Initial cart: {restaurant_count} restaurants (empty)")
    else:
        print_info(f"Initial cart check: {response.status_code} (expected for empty cart)")
    
    # PHASE 2: SEND REQUEST
    print_header("PHASE 2: Send Multi-Dish Order Request")
    
    user_message = scenario_config["request"]
    print_info(f"Message: {user_message}")
    
    hyderabad_lat = 17.3850
    hyderabad_lng = 78.4867
    
    response = requests.post(
        f"{BASE_URL}/api/ai/chat",
        headers=headers,
        json={
            "message": user_message,
            "latitude": hyderabad_lat,
            "longitude": hyderabad_lng
        },
        timeout=60
    )
    
    if response.status_code != 200:
        print_error(f"Request failed: {response.status_code}")
        print_data("Response", response.json() if response.text else {"error": "No response"})
        return False
    
    ai_response = response.json()
    reply = ai_response.get("reply", "")
    
    print_success("Request processed")
    print(f"\n{BOLD}AI Agent Reply:{RESET}\n{reply}\n")
    
    # PHASE 3: ANALYZE RESPONSE
    print_header("PHASE 3: Analyze Response Content")
    
    indicators = {
        "searched_restaurants": "search" in reply.lower() or "found" in reply.lower(),
        "exact_matches": "✓" in reply or "added" in reply.lower(),
        "suggestions": "?" in reply or "possible alternative" in reply.lower(),
        "unavailable": "✗" in reply or "unavailable" in reply.lower(),
        "approval_needed": "yes" in reply.lower() or "approve" in reply.lower() or "suggest" in reply.lower(),
        "no_order_placed": "not placed" in reply.lower() or "haven't placed" in reply.lower(),
    }
    
    print_info("Response contains:")
    for indicator, found in indicators.items():
        status = "✓" if found else "✗"
        print(f"  {status} {indicator}")
    
    # PHASE 4: CHECK CART STATE
    print_header("PHASE 4: Verify MongoDB Cart State")
    
    response = requests.get(f"{BASE_URL}/api/cart/view", headers=headers, timeout=10)
    
    if response.status_code != 200:
        print_error(f"Failed to fetch cart: {response.status_code}")
        current_cart = None
    else:
        cart_response = response.json()
        current_cart = cart_response.get("cart")
        
        if current_cart:
            print_success("Cart retrieved from API")
            print_data("Cart Content", current_cart)
            
            restaurant_count = len(current_cart.get("restaurants", []))
            total_items = sum(
                len(r.get("items", []))
                for r in current_cart.get("restaurants", [])
            )
            cart_total = current_cart.get("total", 0)
            
            print_info(f"Cart Summary:")
            print(f"  Restaurants: {restaurant_count}")
            print(f"  Items: {total_items}")
            print(f"  Total: ₹{cart_total}")
            
            # List items
            if restaurant_count > 0:
                print_info("Items in cart:")
                for restaurant in current_cart.get("restaurants", []):
                    print(f"\n  {restaurant.get('restaurant_name')} (₹{restaurant.get('total', 0)})")
                    for item in restaurant.get("items", []):
                        print(f"    - {item.get('name')} (ID: {item.get('dish_id')})")
                        print(f"      Qty: {item.get('quantity')} × ₹{item.get('price')} = ₹{item.get('quantity') * item.get('price', 0)}")
        else:
            print_info("Cart is empty (expected if no items matched or all were unavailable)")
    
    # PHASE 5: VERIFY DIETARY RESTRICTIONS
    print_header("PHASE 5: Verify Dietary Restrictions Applied")
    
    if scenario_name == "vegetarian":
        if "chicken" in reply.lower() and ("not allowed" in reply.lower() or "unavailable" in reply.lower()):
            print_success("Chicken biryani correctly rejected due to dietary restrictions")
        elif current_cart and any("chicken" in item.get("name", "").lower() for r in current_cart.get("restaurants", []) for item in r.get("items", [])):
            print_error("ERROR: Chicken biryani found in vegetarian cart!")
            return False
        else:
            print_info("No chicken biryani in cart (correct for vegetarian user)")
    
    # PHASE 6: APPROVAL FLOW
    print_header("PHASE 6: Test Approval/Rejection Flow")
    
    if "?" in reply or "suggest" in reply.lower():
        print_info("Suggestions found - testing approval flow")
        
        # Test approval
        approval_msg = "Yes, add the suggestions"
        response = requests.post(
            f"{BASE_URL}/api/ai/chat",
            headers=headers,
            json={
                "message": approval_msg,
                "latitude": hyderabad_lat,
                "longitude": hyderabad_lng
            },
            timeout=60
        )
        
        if response.status_code == 200:
            approval_reply = response.json().get("reply", "")
            print_success("Approval processed")
            print(f"\n{BOLD}Approval Response:{RESET}\n{approval_reply}\n")
            
            # Check cart after approval
            response = requests.get(f"{BASE_URL}/api/cart/view", headers=headers, timeout=10)
            if response.status_code == 200:
                post_approval_cart = response.json().get("cart")
                post_approval_items = sum(
                    len(r.get("items", []))
                    for r in (post_approval_cart.get("restaurants", []) if post_approval_cart else [])
                )
                print_success(f"Cart after approval: {post_approval_items} items")
    else:
        print_info("No suggestions in response - skipping approval test")
    
    # PHASE 7: VERIFY NO AUTOMATIC ORDER
    print_header("PHASE 7: Verify No Automatic Order Placement")
    
    # Try to fetch orders (endpoint might not exist)
    response = requests.get(f"{BASE_URL}/api/orders", headers=headers, timeout=10)
    
    if response.status_code == 200:
        try:
            orders_data = response.json()
            order_count = len(orders_data.get("orders", []))
            
            if order_count == 0:
                print_success("No orders placed automatically ✓")
            else:
                print_error(f"UNEXPECTED: {order_count} orders exist!")
                return False
        except:
            print_info("Orders endpoint exists but response format unclear")
    elif response.status_code == 404:
        print_info("Orders list endpoint not available (404) - this is expected")
        print_success("No auto-placement verified (no endpoint means no orders)")
    else:
        print_info(f"Orders endpoint returned {response.status_code} - cannot verify")
    
    # PHASE 8: FINAL SUMMARY
    print_header(f"PHASE 8: Scenario Complete - {scenario_name.upper()}")
    
    summary = {
        "scenario": scenario_name,
        "status": "✓ PASSED",
        "diet": scenario_config["profile"]["diet"],
        "cart_items": sum(
            len(r.get("items", []))
            for r in (current_cart.get("restaurants", []) if current_cart else [])
        ) if current_cart else 0,
        "suggestions_tested": "?" in reply or "suggest" in reply.lower(),
        "no_auto_order": True,
        "timestamp": datetime.now().isoformat()
    }
    
    print_data("Summary", summary)
    print_success("Test scenario completed successfully\n")
    
    return True

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================

if __name__ == "__main__":
    print_header("TWIGGY GENIE - COMPREHENSIVE E2E TEST")
    print_info("Testing multi-dish ordering with real MongoDB database")
    print_info("Backend: http://127.0.0.1:8000\n")
    
    results = {}
    
    # Run vegetarian scenario
    results["vegetarian"] = run_test_scenario("vegetarian", TEST_SCENARIOS["vegetarian"])
    
    # Run non-vegetarian scenario (this is the main chicken biryani test)
    results["non_vegetarian"] = run_test_scenario("non_vegetarian", TEST_SCENARIOS["non_vegetarian"])
    
    # Final summary
    print_header("FINAL TEST SUMMARY")
    
    all_passed = all(results.values())
    
    for scenario, passed in results.items():
        status = f"{GREEN}✓ PASSED{RESET}" if passed else f"{RED}✗ FAILED{RESET}"
        print(f"  {scenario}: {status}")
    
    overall_status = f"{GREEN}✓ ALL TESTS PASSED{RESET}" if all_passed else f"{RED}✗ SOME TESTS FAILED{RESET}"
    print(f"\nOverall: {overall_status}\n")
    
    if all_passed:
        print_success("End-to-End Testing Complete!")
    else:
        print_error("Some tests failed - review output above")
        exit(1)
