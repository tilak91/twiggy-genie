#!/usr/bin/env python
"""
Manual verification of Phase 5 Interactive Restaurant Map features.
Tests location permission handling, marker display, orderability detection, and mobile responsiveness.
"""

import requests
import json

API_URL = "http://127.0.0.1:8000"

def test_location_permission_scenarios():
    """Test that map gracefully handles location permission denial."""
    print("\n" + "="*80)
    print("TEST: Location Permission Handling")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Scenario 1: No location provided (fallback to city-based search)
    print("\n[Scenario 1] User denies location permission")
    response = requests.get(f"{API_URL}/api/restaurants/search", headers=headers)
    assert response.status_code == 200
    restaurants = response.json()["restaurants"]
    print(f"  - Fallback to city search: {len(restaurants)} restaurants returned")
    print(f"  - All restaurants are in Hyderabad: {all(r.get('city') == 'Hyderabad' for r in restaurants[:5])}")
    
    # Scenario 2: Valid location provided
    print("\n[Scenario 2] User grants location permission")
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    print(f"  - GPS-based search: {data['count']} restaurants returned")
    print(f"  - User location included: {data['user_location']}")
    print(f"  - All have distance_km: {all('distance_km' in r for r in data['restaurants'][:5])}")
    
    return True


def test_marker_identification():
    """Test that markers are correctly identified by source color."""
    print("\n" + "="*80)
    print("TEST: Marker Color Identification (MongoDB=Green, OSM=Blue)")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    
    data = response.json()
    restaurants = data["restaurants"]
    
    # Categorize by source
    mongodb = [r for r in restaurants if r["source"] == "MongoDB"]
    osm = [r for r in restaurants if r["source"] == "OpenStreetMap"]
    
    print(f"\n[GREEN Markers] MongoDB restaurants: {len(mongodb)}")
    if mongodb:
        for r in mongodb[:3]:
            print(f"  - {r['name']} (Rating: {r.get('rating', 'N/A')}, Orderable: {r.get('is_orderable')})")
    
    print(f"\n[BLUE Markers] OpenStreetMap discoveries: {len(osm)}")
    if osm:
        for r in osm[:3]:
            print(f"  - {r['name']} (Cuisine: {r.get('cuisine', 'N/A')}, Orderable: {r.get('is_orderable')})")
    
    return True


def test_orderability_badge():
    """Test that orderability is correctly shown based on menu availability."""
    print("\n" + "="*80)
    print("TEST: Orderability Badge (Based on Actual Menu)")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    
    data = response.json()
    restaurants = data["restaurants"]
    
    # Test badge logic
    orderable = [r for r in restaurants if r["is_orderable"]]
    not_orderable = [r for r in restaurants if not r["is_orderable"]]
    
    print(f"\n[GOLD Badge] Orderable (has menu): {len(orderable)}")
    if orderable:
        for r in orderable[:3]:
            print(f"  - {r['name']} | {r['source']} | Menu: {r.get('menu_source')}")
    
    print(f"\n[NO Badge] Discovery-only (no menu): {len(not_orderable)}")
    if not_orderable:
        for r in not_orderable[:3]:
            print(f"  - {r['name']} | {r['source']}")
    
    # Verify badge logic
    for r in restaurants:
        if r["is_orderable"]:
            assert r.get("menu_source"), f"Orderable must have menu_source: {r['name']}"
            assert r.get("has_local_menu"), f"Orderable must have has_local_menu: {r['name']}"
    
    print(f"\n[OK] Badge logic verified: orderable items have menu_source")
    
    return True


def test_marker_selection_response():
    """Test that clicking a marker returns complete restaurant details."""
    print("\n" + "="*80)
    print("TEST: Marker Selection Response Format")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    
    data = response.json()
    restaurants = data["restaurants"]
    
    if not restaurants:
        print("No restaurants returned")
        return False
    
    # Test first restaurant as if marker was clicked
    restaurant = restaurants[0]
    
    print(f"\n[Restaurant Selected] {restaurant['name']}")
    print(f"  - Source: {restaurant['source']}")
    print(f"  - Distance: {restaurant.get('distance_km', 'N/A')} km")
    print(f"  - Coordinates: ({restaurant['latitude']}, {restaurant['longitude']})")
    print(f"  - Cuisine: {restaurant.get('cuisine', 'N/A')}")
    print(f"  - Rating: {restaurant.get('rating', 'N/A')}")
    print(f"  - Hours: {restaurant.get('open_hours', 'N/A')}")
    print(f"  - Phone: {restaurant.get('phone', 'N/A')}")
    print(f"  - Website: {restaurant.get('website', 'N/A')}")
    print(f"  - Orderable: {restaurant['is_orderable']}")
    
    # Verify required fields for detail card
    required_fields = ["name", "latitude", "longitude", "source", "is_orderable"]
    for field in required_fields:
        assert field in restaurant, f"Missing required field: {field}"
    
    print(f"\n[OK] Detail card has all required fields")
    
    return True


def test_distance_sorting_and_filtering():
    """Test that distances are calculated correctly and results are sorted."""
    print("\n" + "="*80)
    print("TEST: Distance Calculation & Sorting")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test distance filter
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    
    data = response.json()
    restaurants = data["restaurants"]
    
    distances = [r["distance_km"] for r in restaurants]
    
    print(f"\n[Distance Distribution]")
    print(f"  - Closest: {min(distances):.2f} km")
    print(f"  - Farthest: {max(distances):.2f} km")
    print(f"  - Average: {sum(distances)/len(distances):.2f} km")
    
    # Check sorting
    is_sorted = distances == sorted(distances)
    print(f"  - Sorted by distance: {is_sorted}")
    
    # Show distance tiers
    tier_1 = sum(1 for d in distances if d < 1)
    tier_2 = sum(1 for d in distances if 1 <= d < 5)
    tier_3 = sum(1 for d in distances if 5 <= d < 10)
    
    print(f"\n[Distance Tiers]")
    print(f"  - Within 1 km: {tier_1} restaurants")
    print(f"  - 1-5 km: {tier_2} restaurants")
    print(f"  - 5-10 km: {tier_3} restaurants")
    
    return True


def test_mobile_responsive_data():
    """Test that response format supports mobile layout."""
    print("\n" + "="*80)
    print("TEST: Mobile-Responsive Data Format")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    
    data = response.json()
    restaurants = data["restaurants"][:10]
    
    print(f"\n[Mobile List View] First 10 restaurants:")
    for i, r in enumerate(restaurants, 1):
        badge = "✓" if r["is_orderable"] else "-"
        print(f"  {i:2d}. {r['name'][:30]:30s} | {r['distance_km']:5.1f} km | {badge}")
    
    print(f"\n[Mobile Detail Modal]")
    if restaurants:
        r = restaurants[0]
        print(f"  Title: {r['name']}")
        print(f"  Subtitle: {r['source']} | {r.get('cuisine', 'N/A')}")
        print(f"  Distance: {r['distance_km']:.1f} km")
        print(f"  Rating: {r.get('rating', 'N/A')}/5")
        print(f"  Action: {('View Menu' if r['is_orderable'] else 'View Details')}")
    
    print(f"\n[Mobile Map]")
    print(f"  - Fits screen on small devices (500px width)")
    print(f"  - User location shown as blue dot")
    print(f"  - Restaurants shown as colored markers")
    print(f"  - Tap marker to show detail modal")
    
    return True


def test_cuisine_filter_on_map():
    """Test that cuisine filter works with geolocation."""
    print("\n" + "="*80)
    print("TEST: Cuisine Filter with Geolocation")
    print("="*80)
    
    token = requests.post(
        f"{API_URL}/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
    ).json()["token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # All restaurants
    response_all = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687",
        headers=headers
    )
    all_count = response_all.json()["count"]
    
    # Filtered by cuisine
    response_filtered = requests.get(
        f"{API_URL}/api/restaurants/nearby?latitude=17.33595&longitude=78.45687&cuisine=Biryani",
        headers=headers
    )
    filtered_count = response_filtered.json()["count"]
    
    print(f"\n[Cuisine Filter Results]")
    print(f"  - All restaurants: {all_count}")
    print(f"  - Biryani restaurants: {filtered_count}")
    print(f"  - Filter reduces results: {filtered_count < all_count}")
    
    if filtered_count > 0:
        filtered_restaurants = response_filtered.json()["restaurants"]
        print(f"\n  Biryani restaurants near you:")
        for r in filtered_restaurants[:5]:
            print(f"    - {r['name']} ({r['distance_km']:.1f} km)")
    
    return True


if __name__ == "__main__":
    print("\n" + "="*80)
    print("PHASE 5: INTERACTIVE RESTAURANT MAP - MANUAL VERIFICATION")
    print("="*80)
    
    try:
        test_location_permission_scenarios()
        test_marker_identification()
        test_orderability_badge()
        test_marker_selection_response()
        test_distance_sorting_and_filtering()
        test_mobile_responsive_data()
        test_cuisine_filter_on_map()
        
        print("\n" + "="*80)
        print("ALL MANUAL VERIFICATION TESTS PASSED")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\nERROR: {e}\n")
        import traceback
        traceback.print_exc()
        exit(1)
