"""
Integration tests for multi-dish ordering flow.

Tests the complete workflow from parsing through cart verification.
"""

import asyncio
import pytest
from app.services.ai_agent import (
    parse_requested_items,
    _cart_quantities,
)


class TestRequestParsing:
    """Test multi-dish request parsing."""
    
    def test_parse_exact_scenario(self):
        """Test parsing the exact scenario from requirements."""
        message = "Genie, add one chicken biryani, two paneer butter masalas, one coke and three garlic naans to my cart."
        
        items = parse_requested_items(message)
        
        assert len(items) >= 2  # At least multi-dish
        names = [item["name"] for item in items]
        quantities = [item["quantity"] for item in items]
        
        # Find each requested item
        assert any("chicken biryani" in name.lower() for name in names)
        assert any("paneer butter masala" in name.lower() for name in names)
        assert any("coke" in name.lower() for name in names)
        assert any("garlic naan" in name.lower() for name in names)
        
        # Check quantities
        biryani_item = next(item for item in items if "chicken biryani" in item["name"].lower())
        assert biryani_item["quantity"] == 1
        
        paneer_item = next(item for item in items if "paneer butter masala" in item["name"].lower())
        assert paneer_item["quantity"] == 2
        
        coke_item = next(item for item in items if "coke" in item["name"].lower())
        assert coke_item["quantity"] == 1
        
        naan_item = next(item for item in items if "garlic naan" in item["name"].lower())
        assert naan_item["quantity"] == 3
    
    def test_parse_with_commas(self):
        """Test parsing with comma-separated items."""
        message = "add one dosa, two idli, three vada to my cart"
        
        items = parse_requested_items(message)
        
        assert len(items) == 3
        assert items[0]["name"].lower() == "dosa"
        assert items[0]["quantity"] == 1
        assert items[1]["name"].lower() == "idli"
        assert items[1]["quantity"] == 2
        assert items[2]["name"].lower() == "vada"
        assert items[2]["quantity"] == 3
    
    def test_parse_with_and(self):
        """Test parsing with 'and'-separated items."""
        message = "add one biryani and two samosa to my cart"
        
        items = parse_requested_items(message)
        
        assert len(items) == 2
        assert items[0]["quantity"] == 1
        assert items[1]["quantity"] == 2
    
    def test_parse_mixed_separators(self):
        """Test parsing with mixed commas and 'and'."""
        message = "add one dosa, two idli and three vada to my cart"
        
        items = parse_requested_items(message)
        
        assert len(items) >= 2
    
    def test_parse_no_quantity_prefix(self):
        """Test that items without quantity default to 1."""
        message = "add dosa and samosa to my cart"
        
        items = parse_requested_items(message)
        
        assert len(items) == 2
        assert items[0]["quantity"] == 1
        assert items[1]["quantity"] == 1
    
    def test_parse_single_item(self):
        """Test that single items are not parsed (let Gemini handle)."""
        message = "add one dosa to my cart"
        
        items = parse_requested_items(message)
        
        # Single item should return empty (not multi-dish)
        assert len(items) == 0
    
    def test_parse_no_add_action(self):
        """Test that requests without 'add' action are skipped."""
        message = "I want dosa and samosa"
        
        items = parse_requested_items(message)
        
        assert len(items) == 0
    
    def test_parse_protected_dishes(self):
        """Test that 'fish and chips' is protected from splitting."""
        message = "add one fish and chips, two samosa to my cart"
        
        items = parse_requested_items(message)
        
        assert len(items) == 2
        # First item should be "fish and chips", not just "fish"
        assert "fish" in items[0]["name"].lower() and "chips" in items[0]["name"].lower()


class TestCartQuantities:
    """Test cart quantity extraction."""
    
    def test_cart_quantities_empty(self):
        """Empty cart should return empty dict."""
        cart_data = {"cart": {}}
        quantities = _cart_quantities(cart_data)
        assert quantities == {}
    
    def test_cart_quantities_single_restaurant(self):
        """Extract quantities from single restaurant cart."""
        cart_data = {
            "cart": {
                "restaurants": [
                    {
                        "items": [
                            {"dish_id": "D001", "quantity": 2},
                            {"dish_id": "D002", "quantity": 1},
                        ]
                    }
                ]
            }
        }
        
        quantities = _cart_quantities(cart_data)
        
        assert quantities["D001"] == 2
        assert quantities["D002"] == 1
    
    def test_cart_quantities_multiple_restaurants(self):
        """Extract quantities from multi-restaurant cart."""
        cart_data = {
            "cart": {
                "restaurants": [
                    {
                        "items": [
                            {"dish_id": "D001", "quantity": 2},
                        ]
                    },
                    {
                        "items": [
                            {"dish_id": "D002", "quantity": 1},
                        ]
                    }
                ]
            }
        }
        
        quantities = _cart_quantities(cart_data)
        
        assert quantities["D001"] == 2
        assert quantities["D002"] == 1
    
    def test_cart_quantities_same_dish_multiple_restaurants(self):
        """Same dish ID in multiple restaurants should sum quantities."""
        cart_data = {
            "cart": {
                "restaurants": [
                    {
                        "items": [
                            {"dish_id": "D001", "quantity": 2},
                        ]
                    },
                    {
                        "items": [
                            {"dish_id": "D001", "quantity": 3},
                        ]
                    }
                ]
            }
        }
        
        quantities = _cart_quantities(cart_data)
        
        # Quantities should be summed if same dish_id across restaurants
        assert quantities["D001"] == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
