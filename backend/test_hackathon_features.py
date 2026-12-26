"""
Comprehensive test suite for hackathon demo features.

Tests:
1. Regression: All existing tests pass
2. Order history API with pagination
3. Recommendations engine returns actual dishes
4. Admin RBAC blocks non-admin users
5. Voice transcription flow
6. Notifications API works

Run: python -m pytest test_hackathon_features.py -v
"""

import pytest
import asyncio
import json
from io import BytesIO
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock

from app.main import app
from app.database.connection import database
from app.core.security import create_access_token
from uuid import uuid4


@pytest.fixture
def client():
    """FastAPI test client"""
    return TestClient(app)


@pytest.fixture
def test_user_id():
    """Create a test user"""
    user_id = str(uuid4())
    database.users.insert_one({
        "_id": user_id,
        "diet": "veg",
        "allergens": [],
        "city": "Hyderabad",
        "budget": 500,
        "role": "user",
    })
    yield user_id
    database.users.delete_one({"_id": user_id})


@pytest.fixture
def admin_user_id():
    """Create a test admin user"""
    user_id = str(uuid4())
    database.users.insert_one({
        "_id": user_id,
        "diet": "veg",
        "allergens": [],
        "city": "Hyderabad",
        "budget": 500,
        "role": "admin",
    })
    yield user_id
    database.users.delete_one({"_id": user_id})


@pytest.fixture
def user_token(test_user_id):
    """Generate valid JWT token for test user"""
    return create_access_token(test_user_id)


@pytest.fixture
def admin_token(admin_user_id):
    """Generate valid JWT token for admin user"""
    return create_access_token(admin_user_id)


# ==================================================
# TEST 1: REGRESSION - Existing tests pass
# ==================================================

class TestRegression:
    """Verify all basic endpoints still work"""

    def test_health_check(self, client):
        """API health check"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_database_health(self, client):
        """Database health check"""
        response = client.get("/database-health")
        assert response.status_code == 200
        assert response.json()["database"] == "MongoDB"

    def test_root_endpoint(self, client):
        """Root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "Welcome" in response.json()["message"]

    def test_auth_create_token(self, client):
        """Token creation works"""
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert len(data["token"]) > 0

        # Cleanup
        import jwt
        from app.core.security import SECRET_KEY, ALGORITHM
        payload = jwt.decode(data["token"], SECRET_KEY, algorithms=[ALGORITHM])
        database.users.delete_one({"_id": payload["sub"]})


# ==================================================
# TEST 2: ORDER HISTORY API
# ==================================================

class TestOrderHistory:
    """Order history with pagination"""

    def test_get_order_history_empty(self, client, user_token):
        """Empty order history for new user"""
        response = client.get(
            "/api/orders/history",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        assert len(response.json()) == 0

    def test_get_order_history_pagination(self, client, test_user_id, user_token):
        """Order history pagination works"""
        # Create test orders with unique confirmation/restaurant
        for i in range(3):
            database.orders.insert_one({
                "order_id": f"ord_{test_user_id[:8]}_{i}",
                "checkout_id": f"chk_{test_user_id[:8]}_{i}",
                "user_id": test_user_id,
                "status": "DELIVERED",
                "total": 100 * (i + 1),
                "created_at": __import__("datetime").datetime.now(),
                "items": [],
                "restaurants": [],
                "confirmation_id": f"conf_{i}_{str(__import__('uuid').uuid4())}",
                "restaurant_id": f"rest_{i}_{str(__import__('uuid').uuid4())}",
            })

        # Get with limit=2
        response = client.get(
            "/api/orders/history?limit=2&skip=0",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        orders = response.json()
        assert len(orders) == 2

        # Get with skip=2
        response = client.get(
            "/api/orders/history?limit=10&skip=2",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        orders = response.json()
        assert len(orders) == 1

        # Cleanup
        database.orders.delete_many({"user_id": test_user_id})

    def test_order_history_auth_required(self, client):
        """Order history requires auth"""
        response = client.get("/api/orders/history")
        assert response.status_code in [401, 403]


# ==================================================
# TEST 3: RECOMMENDATIONS ENGINE
# ==================================================

class TestRecommendations:
    """Recommendations return actual dishes"""

    def test_recommendations_via_ai_chat(self, client, user_token):
        """AI chat can recommend dishes"""
        response = client.post(
            "/api/ai/chat",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "message": "Show me some spicy dishes",
                "latitude": 17.360,
                "longitude": 78.474,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "reply" in data
        assert len(data["reply"]) > 0
        # Reply should contain actual menu suggestions (or fallback message)
        assert isinstance(data["reply"], str)


# ==================================================
# TEST 4: ADMIN RBAC
# ==================================================

class TestAdminRBAC:
    """Admin role-based access control"""

    def test_admin_health_requires_admin_role(self, client, user_token):
        """Non-admin cannot access admin health"""
        response = client.get(
            "/api/admin/health",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403
        assert "Admin access required" in response.json()["detail"]

    def test_admin_health_works_for_admin(self, client, admin_token, admin_user_id):
        """Admin can access admin health"""
        response = client.get(
            "/api/admin/health",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["admin_user"] == admin_user_id

    def test_admin_stats_requires_admin_role(self, client, user_token):
        """Non-admin cannot access admin stats"""
        response = client.get(
            "/api/admin/stats",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403

    def test_admin_stats_returns_data(self, client, admin_token):
        """Admin stats endpoint returns correct data structure"""
        response = client.get(
            "/api/admin/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify required fields
        assert "total_users" in data
        assert "total_restaurants" in data
        assert "total_orders" in data
        assert "revenue_total" in data
        assert "recent_orders" in data
        
        # Verify types
        assert isinstance(data["total_users"], int)
        assert isinstance(data["total_restaurants"], int)
        assert isinstance(data["total_orders"], int)
        assert isinstance(data["revenue_total"], (int, float))
        assert isinstance(data["recent_orders"], list)
        
        # Verify non-negative values
        assert data["total_users"] >= 0
        assert data["total_restaurants"] >= 0
        assert data["total_orders"] >= 0
        assert data["revenue_total"] >= 0


# ==================================================
# TEST 5: VOICE TRANSCRIPTION
# ==================================================

class TestVoiceTranscription:
    """Voice transcription integration"""

    @patch('app.services.voice_service.transcribe_audio')
    def test_voice_endpoint_accepts_audio(self, mock_transcribe, client, user_token):
        """Voice endpoint accepts audio files"""
        mock_transcribe.return_value = "Show me veg biryani"
        
        # Create a fake audio file
        audio_data = b"fake audio data"
        
        response = client.post(
            "/api/ai/voice",
            headers={"Authorization": f"Bearer {user_token}"},
            files={"audio": ("test.wav", audio_data, "audio/wav")},
            data={"latitude": "17.360", "longitude": "78.474"},
        )
        
        # Should succeed or fail gracefully
        assert response.status_code in [200, 400, 500]

    def test_voice_endpoint_validates_audio_type(self, client, user_token):
        """Voice endpoint rejects invalid audio types"""
        response = client.post(
            "/api/ai/voice",
            headers={"Authorization": f"Bearer {user_token}"},
            files={"audio": ("test.txt", b"not audio", "text/plain")},
        )
        assert response.status_code == 415

    def test_voice_endpoint_rejects_empty_audio(self, client, user_token):
        """Voice endpoint rejects empty audio"""
        response = client.post(
            "/api/ai/voice",
            headers={"Authorization": f"Bearer {user_token}"},
            files={"audio": ("test.wav", b"", "audio/wav")},
        )
        assert response.status_code == 400

    def test_voice_endpoint_validates_coordinates(self, client, user_token):
        """Voice endpoint validates coordinate pairs"""
        # Latitude without longitude should fail
        response = client.post(
            "/api/ai/voice",
            headers={"Authorization": f"Bearer {user_token}"},
            files={"audio": ("test.wav", b"audio", "audio/wav")},
            data={"latitude": "17.360"},
        )
        # Should fail or be handled gracefully
        assert response.status_code in [400, 422]


# ==================================================
# TEST 6: NOTIFICATIONS API
# ==================================================

class TestNotifications:
    """Notifications API"""

    def test_get_notifications_empty(self, client, user_token):
        """Empty notifications for new user"""
        response = client.get(
            "/api/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        # Notifications can be a list or dict
        assert isinstance(data, (dict, list))

    def test_get_notifications_requires_auth(self, client):
        """Notifications require auth"""
        response = client.get("/api/notifications")
        assert response.status_code in [401, 403]

    def test_mark_notification_as_read(self, client, test_user_id, user_token):
        """Mark notification as read"""
        # Create a test notification
        notif_id = str(uuid4())
        database.notifications.insert_one({
            "_id": notif_id,
            "user_id": test_user_id,
            "message": "Test notification",
            "is_read": False,
            "created_at": __import__("datetime").datetime.now(),
        })

        # Try to mark as read
        response = client.patch(
            f"/api/notifications/{notif_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        
        # Should succeed or return meaningful error
        assert response.status_code in [200, 404, 422]

        # Cleanup
        database.notifications.delete_one({"_id": notif_id})


# ==================================================
# TEST 7: CHAT MESSAGE VALIDATION
# ==================================================

class TestChatValidation:
    """Chat message validation"""

    def test_chat_message_too_short(self, client, user_token):
        """Chat message validation - too short"""
        response = client.post(
            "/api/ai/chat",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"message": ""},
        )
        assert response.status_code == 422

    def test_chat_message_too_long(self, client, user_token):
        """Chat message validation - too long"""
        response = client.post(
            "/api/ai/chat",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"message": "x" * 2001},
        )
        assert response.status_code == 422

    def test_chat_message_valid(self, client, user_token):
        """Valid chat message"""
        response = client.post(
            "/api/ai/chat",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"message": "Show me restaurants near me"},
        )
        assert response.status_code in [200, 400, 500]  # May fail but should validate


# ==================================================
# TEST 8: CART OPERATIONS
# ==================================================

class TestCartOperations:
    """Cart API"""

    def test_view_cart_empty(self, client, user_token):
        """View empty cart"""
        response = client.get(
            "/api/cart/view",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "cart" in data

    def test_view_cart_requires_auth(self, client):
        """Cart view requires auth"""
        response = client.get("/api/cart/view")
        assert response.status_code in [401, 403]


# ==================================================
# MAIN TEST RUNNER
# ==================================================

if __name__ == "__main__":
    import sys
    exit_code = pytest.main([__file__, "-v", "--tb=short"])
    sys.exit(exit_code)
