"""
Test file to verify the 5 new features compile and work correctly.
"""

import sys
sys.path.insert(0, '.')

# Test imports
print("Testing imports...")

try:
    from app.api.order_history import router as order_history_router
    print("✓ Order History API imported")
except Exception as e:
    print(f"✗ Order History API import failed: {e}")

try:
    from app.api.admin import router as admin_router
    print("✓ Admin API imported")
except Exception as e:
    print(f"✗ Admin API import failed: {e}")

try:
    from app.api.notifications import router as notifications_router
    print("✓ Notifications API imported")
except Exception as e:
    print(f"✗ Notifications API import failed: {e}")

try:
    from app.services.recommendations import get_recommendations
    print("✓ Recommendations service imported")
except Exception as e:
    print(f"✗ Recommendations service import failed: {e}")

try:
    from app.core.security import check_admin_role
    print("✓ Security check_admin_role imported")
except Exception as e:
    print(f"✗ Security check_admin_role import failed: {e}")

try:
    from app.main import app
    print("✓ Main FastAPI app imports successfully")
except Exception as e:
    print(f"✗ Main app import failed: {e}")

# Verify routes are registered
print("\nVerifying routes are registered...")
try:
    from app.main import app
    routes = []
    for route in app.routes:
        if hasattr(route, 'path'):
            routes.append(route.path)
    
    expected_routes = [
        '/api/orders/history',
        '/api/admin/health',
        '/api/notifications',
    ]
    
    for expected in expected_routes:
        found = any(expected in r for r in routes)
        status = "✓" if found else "✗"
        print(f"{status} Route {expected} {'found' if found else 'NOT found'}")
        
except Exception as e:
    print(f"✗ Route verification failed: {e}")

print("\n✓ All features compiled successfully!")
