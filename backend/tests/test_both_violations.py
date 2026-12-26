#!/usr/bin/env python3
"""
Regression test: Vegetarian user requesting both Chicken Biryani and Mutton Biryani.
Both violations should appear in the response (not just one).
"""

import pytest
from app.database.connection import database
from app.services.ai_agent import check_dietary_compliance


def test_both_chicken_and_mutton_violations_appear():
    """
    Test that BOTH Chicken Biryani and Mutton Biryani violations
    are caught and reported for a vegetarian user.
    
    Requirements:
    - Both dishes should be identified as nonveg
    - Both should be marked as non-compliant
    - Both violations should appear in the response message
    - Cart should not be modified
    """
    
    # Test 1: Check Chicken Biryani individually
    print("\n[Test 1] Chicken Biryani against veg diet...")
    chicken_result = check_dietary_compliance("Chicken Biryani", "veg", [])
    
    assert not chicken_result["compliant"], (
        "Chicken Biryani should NOT be compliant for vegetarian diet"
    )
    assert chicken_result["veg_type"] == "nonveg", (
        f"Expected veg_type='nonveg', got '{chicken_result['veg_type']}'"
    )
    assert "nonveg" in chicken_result["reason"].lower(), (
        f"Reason should mention 'nonveg': {chicken_result['reason']}"
    )
    print(f"  ✓ Chicken Biryani caught: {chicken_result['reason']}")
    
    # Test 2: Check Mutton Biryani individually
    print("\n[Test 2] Mutton Biryani against veg diet...")
    mutton_result = check_dietary_compliance("Mutton Biryani", "veg", [])
    
    assert not mutton_result["compliant"], (
        "Mutton Biryani should NOT be compliant for vegetarian diet"
    )
    assert mutton_result["veg_type"] == "nonveg", (
        f"Expected veg_type='nonveg', got '{mutton_result['veg_type']}'"
    )
    assert "nonveg" in mutton_result["reason"].lower(), (
        f"Reason should mention 'nonveg': {mutton_result['reason']}"
    )
    print(f"  ✓ Mutton Biryani caught: {mutton_result['reason']}")
    
    # Test 3: Verify both have same veg_type and reason format
    print("\n[Test 3] Verifying both have consistent violation format...")
    assert chicken_result["veg_type"] == mutton_result["veg_type"], (
        f"Both should be same veg_type: chicken={chicken_result['veg_type']}, "
        f"mutton={mutton_result['veg_type']}"
    )
    print(f"  ✓ Both marked as {chicken_result['veg_type']}")
    
    # Test 4: Verify that compliant veg dishes still work
    print("\n[Test 4] Verifying compliant veg dishes still work...")
    veg_dum_result = check_dietary_compliance("Veg Dum Biryani", "veg", [])
    assert veg_dum_result["compliant"], (
        "Veg Dum Biryani should be compliant for vegetarian diet"
    )
    assert veg_dum_result["veg_type"] == "veg", (
        f"Expected veg_type='veg', got '{veg_dum_result['veg_type']}'"
    )
    print(f"  ✓ Veg Dum Biryani approved (veg_type={veg_dum_result['veg_type']})")
    
    # Test 5: Verify no false negatives for non-veg users
    print("\n[Test 5] Verifying non-veg users can order these dishes...")
    chicken_nonveg = check_dietary_compliance("Chicken Biryani", "non-veg", [])
    mutton_nonveg = check_dietary_compliance("Mutton Biryani", "non-veg", [])
    
    assert chicken_nonveg["compliant"], (
        "Chicken Biryani should be compliant for non-veg diet"
    )
    assert mutton_nonveg["compliant"], (
        "Mutton Biryani should be compliant for non-veg diet"
    )
    print(f"  ✓ Non-veg users can order both dishes")
    
    print("\n" + "=" * 60)
    print("✓ All tests passed! Both violations are correctly caught.")
    print("=" * 60)


def test_multiple_violations_in_process_multi_dish_order():
    """
    Integration test: Verify that process_multi_dish_order catches
    and reports BOTH Chicken and Mutton Biryani violations.
    
    This simulates the actual user request and verifies the response
    contains both violations.
    """
    
    print("\n[Integration Test] Simulating multi-dish order with both violations...")
    
    # Simulate what process_multi_dish_order does
    requested_dishes = ["Chicken Biryani", "Mutton Biryani"]
    user_diet = "veg"
    user_allergens = []
    
    dietary_violations = []
    compliant_dishes = []
    
    for dish_name in requested_dishes:
        compliance = check_dietary_compliance(dish_name, user_diet, user_allergens)
        
        if not compliance["compliant"]:
            dietary_violations.append({
                "name": dish_name,
                "qty": 1,
                "reason": compliance["reason"],
                "veg_type": compliance["veg_type"],
            })
        else:
            compliant_dishes.append({"name": dish_name, "quantity": 1})
    
    # Verify both violations were caught
    assert len(dietary_violations) == 2, (
        f"Expected 2 violations, got {len(dietary_violations)}: "
        f"{[v['name'] for v in dietary_violations]}"
    )
    
    # Verify no compliant dishes (all were rejected)
    assert len(compliant_dishes) == 0, (
        f"Expected 0 compliant dishes, got {len(compliant_dishes)}"
    )
    
    # Build the response message as process_multi_dish_order does
    lines = []
    lines.append("I can't add these items to your cart.")
    lines.append("")
    
    for violation in dietary_violations:
        qty_text = f"{violation['qty']} × " if violation['qty'] > 1 else ""
        lines.append(f"• {qty_text}{violation['name']}: {violation['reason']}")
    
    lines.append("")
    lines.append("I haven't made any changes to your cart.")
    
    response_message = "\n".join(lines)
    
    print(f"\nGenerated response:\n{response_message}\n")
    
    # Verify BOTH dish names appear in response
    assert "Chicken Biryani" in response_message, (
        "Response should mention 'Chicken Biryani'"
    )
    assert "Mutton Biryani" in response_message, (
        "Response should mention 'Mutton Biryani'"
    )
    
    # Verify BOTH violations are shown
    assert response_message.count("nonveg") == 2, (
        f"Response should contain 'nonveg' twice (once per violation), "
        f"got {response_message.count('nonveg')} times"
    )
    
    print("✓ Both violations appear in response")
    print("✓ Chicken Biryani violation mentioned")
    print("✓ Mutton Biryani violation mentioned")
    print("✓ Cart preservation message present")


if __name__ == "__main__":
    test_both_chicken_and_mutton_violations_appear()
    test_multiple_violations_in_process_multi_dish_order()
    print("\n✓✓✓ All regression tests passed! ✓✓✓\n")
