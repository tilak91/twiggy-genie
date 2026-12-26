#!/usr/bin/env python3
"""Debug dietary check function."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.ai_agent import check_dietary_compliance

dishes = [
    "Chicken Biryani",
    "Mutton Biryani",
    "Veg Dum Biryani",
    "Paneer Biryani",
]

print("\nTesting dietary compliance for vegetarian user:")
print("="*80)

for dish in dishes:
    result = check_dietary_compliance(dish, "veg")
    print(f"\n{dish}:")
    print(f"  Compliant: {result['compliant']}")
    print(f"  Veg Type: {result['veg_type']}")
    print(f"  Reason: {result['reason']}")
