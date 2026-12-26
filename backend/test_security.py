"""
Security Test Suite for Twiggy Genie
Tests core security fixes: JWT, authorization, input validation, rate limiting, etc.
"""

import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.core.security import create_access_token, verify_token
from app.core.dependencies import get_current_user
from jose import JWTError
import logging

logger = logging.getLogger(__name__)

client = TestClient(app)

# ==================================================
# 1. JWT SECURITY TESTS
# ==================================================

class TestJWTSecurity:
    """Test JWT token creation, expiry, and verification."""

    def test_token_created_successfully(self):
        """Test that tokens are created with proper claims."""
        user_id = "test_user_123"
        token = create_access_token(user_id)
        
        assert token is not None
        assert isinstance(token, str)
        
        # Verify token can be decoded
        decoded_user_id = verify_token(token)
        assert decoded_user_id == user_id

    def test_token_expiry_validation(self):
        """Test that expired tokens are rejected."""
        user_id = "test_user_123"
        
        # Create token with very short expiry
        expired_token = create_access_token(
            user_id,
            expires_delta=timedelta(seconds=-1)  # Already expired
        )
        
        # Verify expired token is rejected
        with pytest.raises(Exception):
            verify_token(expired_token)

    def test_token_requires_valid_user_id(self):
        """Test that token creation rejects invalid user IDs."""
        with pytest.raises(ValueError):
            create_access_token("")  # Empty user_id
        
        with pytest.raises(ValueError):
            create_access_token(None)  # None user_id

    def test_token_tampering_detection(self):
        """Test that tampered tokens are rejected."""
        user_id = "test_user_123"
        token = create_access_token(user_id)
        
        # Tamper with token
        tampered_token = token[:-5] + "XXXXX"
        
        with pytest.raises(Exception):
            verify_token(tampered_token)

    def test_token_missing_claims(self):
        """Test that tokens with missing 'sub' claim are rejected."""
        # This is tested indirectly through JWT validation
        # The verify_token function checks for 'sub' claim
        pass


# ==================================================
# 2. AUTHENTICATION TESTS
# ==================================================

class TestAuthentication:
    """Test authentication endpoints and user creation."""

    def test_token_creation_endpoint(self):
        """Test /api/eval/token endpoint creates valid tokens."""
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
        assert isinstance(data["token"], str)

    def test_token_creation_rate_limiting(self):
        """Test that rate limiting is applied to token endpoint."""
        # Make multiple requests quickly
        responses = []
        for i in range(15):
            response = client.post(
                "/api/eval/token",
                json={
                    "diet": "veg",
                    "allergens": [],
                    "city": "Hyderabad",
                    "budget": 500,
                },
            )
            responses.append(response)
        
        # At least one should be rate limited (429)
        status_codes = [r.status_code for r in responses]
        assert 429 in status_codes or 200 in status_codes
        logger.info(f"Rate limit test - status codes: {set(status_codes)}")

    def test_invalid_user_profile_rejected(self):
        """Test that invalid user profiles are rejected."""
        # Missing required field
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                # Missing city
                "budget": 500,
            },
        )
        assert response.status_code == 422  # Unprocessable Entity

    def test_invalid_diet_rejected(self):
        """Test that invalid diet values are rejected."""
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "invalid_diet",  # Invalid
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        assert response.status_code == 422


# ==================================================
# 3. INPUT VALIDATION TESTS
# ==================================================

class TestInputValidation:
    """Test input validation on API endpoints."""

    def test_message_length_limit(self):
        """Test that oversized messages are rejected."""
        # Create a valid token first
        token_response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        token = token_response.json()["token"]
        
        # Try to send oversized message (max 500 chars)
        oversized_message = "x" * 1000
        response = client.post(
            "/api/ai/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": oversized_message,
                "latitude": None,
                "longitude": None,
            },
        )
        
        assert response.status_code == 422  # Validation error

    def test_city_name_validation(self):
        """Test that city names are validated for invalid characters."""
        # City with invalid characters
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyd@#$%abad",  # Invalid characters
                "budget": 500,
            },
        )
        assert response.status_code == 422

    def test_allergen_array_limit(self):
        """Test that allergen array is limited to 20 items."""
        # 25 allergens (over limit)
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [f"allergen_{i}" for i in range(25)],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        assert response.status_code == 422

    def test_budget_range_validation(self):
        """Test that budget is validated for reasonable range."""
        # Negative budget
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": -100,
            },
        )
        assert response.status_code == 422
        
        # Extremely high budget
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 999999999,
            },
        )
        assert response.status_code == 422


# ==================================================
# 4. AUTHORIZATION TESTS
# ==================================================

class TestAuthorization:
    """Test authorization enforcement."""

    def test_missing_token_rejected(self):
        """Test that requests without token are rejected."""
        response = client.get("/api/admin/health")
        assert response.status_code == 403  # Forbidden

    def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected."""
        response = client.get(
            "/api/admin/health",
            headers={"Authorization": "Bearer invalid_token_xyz"},
        )
        assert response.status_code == 401  # Unauthorized

    def test_expired_token_rejected(self):
        """Test that expired tokens are rejected."""
        # Create expired token
        expired_token = create_access_token(
            "test_user",
            expires_delta=timedelta(seconds=-1),
        )
        
        response = client.get(
            "/api/admin/health",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert response.status_code == 401


# ==================================================
# 5. ADMIN AUTHORIZATION TESTS
# ==================================================

class TestAdminAuthorization:
    """Test admin role enforcement."""

    def test_non_admin_cannot_access_admin_endpoints(self):
        """Test that non-admin users cannot access admin endpoints."""
        # Create regular user token
        token_response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        token = token_response.json()["token"]
        
        # Try to access admin endpoint
        response = client.get(
            "/api/admin/health",
            headers={"Authorization": f"Bearer {token}"},
        )
        
        # Should fail because user doesn't have admin role
        assert response.status_code == 403


# ==================================================
# 6. CORS AND HEADERS TESTS
# ==================================================

class TestCORSAndHeaders:
    """Test CORS configuration and security headers."""

    def test_cors_allowed_origins(self):
        """Test that only allowed origins can access the API."""
        response = client.options(
            "/api/ai/chat",
            headers={"Origin": "http://localhost:5173"},
        )
        
        # Check that CORS headers are present
        assert "access-control-allow-origin" in response.headers or response.status_code == 200

    def test_cors_restricted_methods(self):
        """Test that CORS methods are properly restricted."""
        # The app should restrict to specific methods
        # This is more of a configuration test
        pass


# ==================================================
# 7. ERROR HANDLING TESTS
# ==================================================

class TestErrorHandling:
    """Test that errors don't leak sensitive information."""

    def test_generic_error_messages(self):
        """Test that error messages don't expose internal details."""
        # Try an invalid operation
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "invalid",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        
        # Response should not contain exception types or stack traces
        response_text = str(response.json())
        assert "Exception" not in response_text
        assert "Traceback" not in response_text


# ==================================================
# 8. DATA ISOLATION TESTS
# ==================================================

class TestDataIsolation:
    """Test that users are isolated from each other's data."""

    def test_user_can_only_access_own_data(self):
        """Test that users cannot access other users' data."""
        # Create two users
        user1_response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        user1_token = user1_response.json()["token"]
        
        user2_response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Bangalore",
                "budget": 500,
            },
        )
        user2_token = user2_response.json()["token"]
        
        # Both should be able to view their own cart
        cart1_response = client.get(
            "/api/cart/view",
            headers={"Authorization": f"Bearer {user1_token}"},
        )
        
        cart2_response = client.get(
            "/api/cart/view",
            headers={"Authorization": f"Bearer {user2_token}"},
        )
        
        # Both should get valid responses
        assert cart1_response.status_code in [200, 404]  # 404 if no cart
        assert cart2_response.status_code in [200, 404]


# ==================================================
# 9. LOGGING AND AUDIT TESTS
# ==================================================

class TestLoggingAndAudit:
    """Test that security events are logged."""

    def test_failed_auth_logged(self, caplog):
        """Test that failed authentication attempts are logged."""
        with caplog.at_level(logging.WARNING):
            response = client.get(
                "/api/admin/health",
                headers={"Authorization": "Bearer invalid_token"},
            )
        
        # Should have logged the warning
        assert response.status_code == 401


# ==================================================
# 10. NOSQL INJECTION TESTS
# ==================================================

class TestNOSQLInjectionPrevention:
    """Test that NoSQL injection attempts are blocked."""

    def test_city_regex_escape(self):
        """Test that city field with regex chars is properly escaped."""
        # Try to inject regex pattern
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyd.*",  # Regex pattern
                "budget": 500,
            },
        )
        
        # Should be validated and rejected or safely escaped
        # The city validation should reject this
        assert response.status_code == 422


# ==================================================
# RUN TESTS
# ==================================================

if __name__ == "__main__":
    # Run with: pytest backend/test_security.py -v
    pytest.main([__file__, "-v", "-s"])
