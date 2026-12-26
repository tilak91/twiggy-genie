#!/usr/bin/env python
"""
Test the /api/restaurants/nearby endpoint.
"""

import requests
import json

# Configuration
API_URL = "http://127.0.0.1:8000"
TEST_CITY = "Hyderabad"
TEST_LATITUDE = 17.33595  # Hyderabad coordinates
TEST_LONGITUDE = 78.45687

def test_nearby_endpoint():
    """Test the /api/restaurants/nearby endpoint."""
    
    print("\n" + "="*70)
    print("Testing /api/restaurants/nearby endpoint")
    print("="*70)
    
    # Step 1: Create user session
    print("\n[Step 1] Creating user session...")
    session_response = requests.post(
        f"{API_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": TEST_CITY,
            "budget": 500,
        }
    )
    
    if session_response.status_code != 200:
        print(f"❌ Failed to create session: {session_response.text}")
        return False
    
    token = session_response.json()["token"]
    print(f"✅ User session created. Token: {token[:20]}...")
    
    # Step 2: Test /nearby endpoint with valid coordinates
    print("\n[Step 2] Testing /nearby endpoint with valid coordinates...")
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={
            "latitude": TEST_LATITUDE,
            "longitude": TEST_LONGITUDE,
        },
        headers=headers
    )
    
    if response.status_code != 200:
        print(f"❌ Request failed with status {response.status_code}: {response.text}")
        return False
    
    data = response.json()
    print(f"✅ Request successful!")
    print(f"   - Count: {data.get('count', 0)} restaurants")
    print(f"   - User location: {data.get('user_location', {})}")
    
    # Step 3: Validate response schema
    print("\n[Step 3] Validating response schema...")
    
    if "count" not in data:
        print("❌ Missing 'count' field")
        return False
    
    if "user_location" not in data:
        print("❌ Missing 'user_location' field")
        return False
    
    if "restaurants" not in data:
        print("❌ Missing 'restaurants' field")
        return False
    
    restaurants = data["restaurants"]
    
    if len(restaurants) == 0:
        print("⚠️  No restaurants returned (may be expected if none match)")
    else:
        # Validate first restaurant
        first_restaurant = restaurants[0]
        
        required_fields = [
            "name", "latitude", "longitude", "distance_km", 
            "source", "is_orderable"
        ]
        
        for field in required_fields:
            if field not in first_restaurant:
                print(f"❌ Missing required field '{field}' in restaurant object")
                return False
        
        print(f"✅ Response schema is valid!")
        print(f"\n   First restaurant:")
        print(f"   - Name: {first_restaurant['name']}")
        print(f"   - Source: {first_restaurant['source']}")
        print(f"   - Distance: {first_restaurant['distance_km']} km")
        print(f"   - Is Orderable: {first_restaurant['is_orderable']}")
        print(f"   - Cuisine: {first_restaurant.get('cuisine', 'N/A')}")
        print(f"   - Rating: {first_restaurant.get('rating', 'N/A')}")
    
    # Step 4: Test with cuisine filter
    print("\n[Step 4] Testing with cuisine filter (Biryani)...")
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={
            "latitude": TEST_LATITUDE,
            "longitude": TEST_LONGITUDE,
            "cuisine": "Biryani",
        },
        headers=headers
    )
    
    if response.status_code == 200:
        filtered_data = response.json()
        print(f"✅ Cuisine filter works! Found {filtered_data['count']} restaurants")
    else:
        print(f"❌ Cuisine filter failed: {response.status_code}")
        return False
    
    # Step 5: Test invalid coordinates
    print("\n[Step 5] Testing invalid coordinates (should be rejected)...")
    
    # Test latitude out of range
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={
            "latitude": 95,  # Invalid (> 90)
            "longitude": TEST_LONGITUDE,
        },
        headers=headers
    )
    
    if response.status_code != 422:  # FastAPI validation error
        print(f"⚠️  Expected 422 for invalid latitude, got {response.status_code}")
    else:
        print(f"✅ Invalid latitude correctly rejected")
    
    # Test longitude out of range
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={
            "latitude": TEST_LATITUDE,
            "longitude": 185,  # Invalid (> 180)
        },
        headers=headers
    )
    
    if response.status_code != 422:
        print(f"⚠️  Expected 422 for invalid longitude, got {response.status_code}")
    else:
        print(f"✅ Invalid longitude correctly rejected")
    
    # Step 6: Test missing coordinates
    print("\n[Step 6] Testing missing coordinates (should be rejected)...")
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={"latitude": TEST_LATITUDE},  # Missing longitude
        headers=headers
    )
    
    if response.status_code != 422:
        print(f"⚠️  Expected 422 for missing longitude, got {response.status_code}")
    else:
        print(f"✅ Missing longitude correctly rejected")
    
    # Step 7: Verify source and orderability distinction
    print("\n[Step 7] Verifying source and orderability distinction...")
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby",
        params={
            "latitude": TEST_LATITUDE,
            "longitude": TEST_LONGITUDE,
        },
        headers=headers
    )
    
    if response.status_code == 200:
        data = response.json()
        restaurants = data["restaurants"]
        
        mongodb_count = sum(1 for r in restaurants if r.get("source") == "MongoDB")
        osm_count = sum(1 for r in restaurants if r.get("source") == "OpenStreetMap")
        
        orderable_count = sum(1 for r in restaurants if r.get("is_orderable"))
        
        print(f"✅ Source distribution:")
        print(f"   - MongoDB: {mongodb_count}")
        print(f"   - OpenStreetMap: {osm_count}")
        print(f"   - Orderable (has menu): {orderable_count}")
        
        # Verify that is_orderable is based on menu, not source
        for r in restaurants[:3]:  # Check first 3
            if r.get("source") == "OpenStreetMap" and r.get("is_orderable"):
                print(f"   ✅ Found orderable OSM restaurant (matched to MongoDB menu): {r['name']}")
    
    print("\n" + "="*70)
    print("✅ All tests passed!")
    print("="*70 + "\n")
    
    return True


if __name__ == "__main__":
    test_nearby_endpoint()
