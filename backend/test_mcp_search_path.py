#!/usr/bin/env python3
"""
Test the EXACT MCP flow to see what search_restaurants returns
through the MCP server (not direct service).
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("=" * 70)
print("TESTING MCP SEARCH_RESTAURANTS PATH")
print("=" * 70)

# Step 1: Create a vegetarian user
print("\n[STEP 1] Creating vegetarian user...")
user_response = requests.post(
    f"{BASE_URL}/api/eval/token",
    json={
        "email": "mcp_test@example.com",
        "name": "MCP Test User",
        "diet": "veg",
        "city": "Hyderabad",
        "budget": 1000,
        "allergens": []
    },
    timeout=10
)

token = user_response.json()["token"]
print(f"[OK] Token: {token[:20]}...")

# Step 2: Make an MCP call to search_restaurants through the actual MCP server
print("\n[STEP 2] Calling search_restaurants via MCP interface...")

# The MCP interface endpoint
mcp_url = f"{BASE_URL}/mcp"

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json",
    "MCP-Protocol-Version": "2024-11-05"
}

# Initialize MCP
print("\n  Initializing MCP protocol...")
init_response = requests.post(
    mcp_url,
    headers=headers,
    json={
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "debug-client",
                "version": "1.0.0",
            },
        },
    },
    timeout=10
)

print(f"  Init status: {init_response.status_code}")

# Send initialized notification
print("  Sending initialized notification...")
notif_response = requests.post(
    mcp_url,
    headers=headers,
    json={
        "jsonrpc": "2.0",
        "method": "notifications/initialized",
    },
    timeout=10
)

print(f"  Notification status: {notif_response.status_code}")

# Call search_restaurants
print("\n  Calling search_restaurants with GPS coordinates...")
search_response = requests.post(
    mcp_url,
    headers=headers,
    json={
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "search_restaurants",
            "arguments": {
                "user_latitude": 17.3850,
                "user_longitude": 78.4867,
                "only_open": False,
                "cuisine": None
            },
        },
    },
    timeout=60
)

print(f"  Search response status: {search_response.status_code}")

search_data = search_response.json()

# Parse the response
if "result" in search_data:
    result_text = search_data["result"][0].get("text", "{}")
    try:
        result_json = json.loads(result_text)
        
        print(f"\n[RESULTS]")
        print(f"  Search type: {result_json.get('search_type')}")
        print(f"  Restaurants count: {result_json.get('count')}")
        
        restaurants = result_json.get("restaurants", [])
        
        print(f"\n  First 10 restaurants returned by MCP:")
        for i, r in enumerate(restaurants[:10]):
            print(f"    {i+1}. {r.get('name')} (ID: {r.get('id')}, " \
                  f"has_menu: {r.get('has_local_menu')}, orderable: {r.get('is_orderable')})")
        
        if len(restaurants) > 10:
            print(f"    ... and {len(restaurants) - 10} more")
        
        # Check for target restaurants
        print(f"\n  Checking for target restaurants:")
        tiffin_found = False
        masala_found = False
        
        for r in restaurants:
            if "Tiffin Express 76" in r.get("name", ""):
                tiffin_found = True
                print(f"    ✓ Tiffin Express 76: has_menu={r.get('has_local_menu')}, orderable={r.get('is_orderable')}")
            if "Masala Point 100" in r.get("name", ""):
                masala_found = True
                print(f"    ✓ Masala Point 100: has_menu={r.get('has_local_menu')}, orderable={r.get('is_orderable')}")
        
        if not tiffin_found:
            print(f"    ✗ Tiffin Express 76: NOT FOUND")
        if not masala_found:
            print(f"    ✗ Masala Point 100: NOT FOUND")
        
        # Count orderable restaurants
        orderable_count = sum(1 for r in restaurants if r.get("is_orderable") is True)
        print(f"\n  Orderable restaurants: {orderable_count} out of {len(restaurants)}")
        
    except json.JSONDecodeError as e:
        print(f"  Could not parse response: {e}")
        print(f"  Raw text: {result_text[:200]}")
else:
    print(f"  Error in response: {search_data}")

print("\n" + "=" * 70)
print("MCP TEST COMPLETE")
print("=" * 70)
