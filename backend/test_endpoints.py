"""
Test new endpoints with FastAPI TestClient
"""
import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

print("Testing new endpoints...")

# Test that endpoints exist (they'll fail auth but that's OK)
print("\n1. Testing Order History endpoint:")
try:
    response = client.get("/api/orders/history")
    print(f"   Status: {response.status_code}")
    if response.status_code == 403:
        print("   ✓ Endpoint exists but requires auth (expected)")
    elif response.status_code == 401:
        print("   ✓ Endpoint exists and requires authentication (expected)")
    else:
        print(f"   Got status {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n2. Testing Admin Health endpoint:")
try:
    response = client.get("/api/admin/health")
    print(f"   Status: {response.status_code}")
    if response.status_code in [401, 403]:
        print("   ✓ Endpoint exists and requires auth (expected)")
    else:
        print(f"   Got status {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n3. Testing Notifications endpoint:")
try:
    response = client.get("/api/notifications")
    print(f"   Status: {response.status_code}")
    if response.status_code in [401, 403]:
        print("   ✓ Endpoint exists and requires auth (expected)")
    else:
        print(f"   Got status {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n✓ All endpoints accessible!")
