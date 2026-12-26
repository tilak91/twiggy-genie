"""
Regression tests for Twiggy Genie fixes:
- Groq tool_call_id preservation across single, multiple, error, and multi-round tool calls
- Tool-pair-safe message pruning and validation/repair
- groq_service OpenAI-compatible tool message formatting
- Order history schema (top-level restaurant_id/items docs)
- Admin RBAC & JSON-safe /api/admin/orders serialization
- Notifications creation & read/unread flow
- Dietary compliance (veg, jain, eggetarian, case-insensitive multi-allergen)
- Menu filtering & boolean quantity rejection
"""

import json
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.connection import database
from app.core.security import create_access_token
from app.services.ai_agent import (
    run_genie_agent,
    prune_messages_by_tokens,
    validate_and_repair_tool_messages,
    check_dietary_compliance,
    conversation_history,
)
from app.services.groq_service import (
    format_tool_result_message,
    build_conversation_messages,
)
from app.services.menu_service import filter_menu_dishes
from app.services.restaurant_service import search_restaurants_by_menu
from app.services.order_simulator import update_order_statuses


def _make_user(user_id: str, city: str = "Hyderabad", diet: str = "veg", allergens=None, budget: float = 500, role: str = "user"):
    database.users.replace_one(
        {"_id": user_id},
        {
            "_id": user_id,
            "city": city,
            "diet": diet,
            "allergens": allergens or [],
            "budget": budget,
            "role": role,
        },
        upsert=True,
    )
    return create_access_token(user_id)


def _cleanup_user(user_id: str):
    database.users.delete_one({"_id": user_id})
    database.carts.delete_one({"user_id": user_id})
    database.orders.delete_many({"user_id": user_id})
    database.order_confirmations.delete_many({"user_id": user_id})
    database.notifications.delete_many({"user_id": user_id})


# ==================================================
# 1. GROQ TOOL_CALL_ID & MULTI-ROUND TESTS
# ==================================================

@pytest.mark.asyncio
async def test_multi_round_tool_calling_keeps_tools_enabled_and_preserves_ids():
    """
    Ensure Round 2 (after a role='tool' message) STILL sends tools with tool_choice='auto'
    and preserves exact tool_call_id matching across multiple sequential rounds.
    """
    token = "test_multi_round_token"
    conversation_history.pop(token, None)

    tc1 = Mock()
    tc1.id = "call_round1_search"
    tc1.function.name = "search_restaurants"
    tc1.function.arguments = json.dumps({"only_open": True})

    msg1 = Mock(content=None, tool_calls=[tc1])
    resp1 = Mock(choices=[Mock(message=msg1)])

    tc2 = Mock()
    tc2.id = "call_round2_menu"
    tc2.function.name = "get_menu"
    tc2.function.arguments = json.dumps({"restaurant_id": "R001"})

    msg2 = Mock(content="", tool_calls=[tc2])
    resp2 = Mock(choices=[Mock(message=msg2)])

    msg3 = Mock(content="Here are the verified spicy vegetarian dishes under ₹300.", tool_calls=None)
    resp3 = Mock(choices=[Mock(message=msg3)])

    with patch("app.services.ai_agent.groq_client") as mock_groq, \
         patch("app.services.ai_agent.call_mcp_tool", new_callable=AsyncMock) as mock_mcp:

        mock_groq.chat.completions.create = AsyncMock(side_effect=[resp1, resp2, resp3])
        mock_mcp.side_effect = [
            {"restaurants": [{"restaurant_id": "R001", "name": "Test Kitchen", "has_local_menu": True, "is_orderable": True}]},
            {"restaurant": {"id": "R001", "name": "Test Kitchen"}, "dishes": [{"id": "D001", "name": "Spicy Paneer", "price": 240}]},
        ]

        reply = await run_genie_agent(
            token=token,
            user_message="I want spicy vegetarian food under ₹300",
        )

    assert "spicy vegetarian" in reply.lower()
    assert mock_groq.chat.completions.create.call_count == 3
    assert mock_mcp.call_count == 2

    # Round 2 MUST still send tools and tool_choice='auto'
    round2_kwargs = mock_groq.chat.completions.create.call_args_list[1].kwargs
    assert "tools" in round2_kwargs and len(round2_kwargs["tools"]) > 0
    assert round2_kwargs["tool_choice"] == "auto"

    # Every role='tool' message sent to Groq must have non-empty matching tool_call_id
    for call in mock_groq.chat.completions.create.call_args_list:
        msgs = call.kwargs["messages"]
        assistant_ids = set()
        for m in msgs:
            if m.get("role") == "assistant" and m.get("tool_calls"):
                for tc in m["tool_calls"]:
                    assistant_ids.add(tc["id"])
            elif m.get("role") == "tool":
                assert m.get("tool_call_id"), f"Missing tool_call_id in {m}"
                assert m["tool_call_id"] in assistant_ids

    conversation_history.pop(token, None)


@pytest.mark.asyncio
async def test_missing_tool_call_id_from_llm_aborts_safely():
    """If Groq ever returns a tool call with empty/missing id, abort without sending invalid role='tool'."""
    token = "test_missing_id_token"
    conversation_history.pop(token, None)

    tc = Mock()
    tc.id = ""
    tc.function.name = "search_restaurants"
    tc.function.arguments = "{}"

    resp = Mock(choices=[Mock(message=Mock(content=None, tool_calls=[tc]))])

    with patch("app.services.ai_agent.groq_client") as mock_groq, \
         patch("app.services.ai_agent.call_mcp_tool", new_callable=AsyncMock) as mock_mcp:
        mock_groq.chat.completions.create = AsyncMock(return_value=resp)
        reply = await run_genie_agent(token=token, user_message="Find food")

    assert "incomplete tool request" in reply.lower()
    mock_mcp.assert_not_called()
    conversation_history.pop(token, None)


def test_validate_and_repair_drops_orphaned_and_missing_id_tool_messages():
    messages = [
        {"role": "system", "content": "sys"},
        {"role": "tool", "content": "orphan"},
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"id": "call_ok", "type": "function", "function": {"name": "view_cart", "arguments": "{}"}},
                {"id": "call_unanswered", "type": "function", "function": {"name": "get_menu", "arguments": "{}"}},
            ],
        },
        {"role": "tool", "tool_call_id": "call_ok", "content": "{}"},
        {"role": "tool", "content": "missing id"},
        {"role": "tool", "tool_call_id": "wrong_id", "content": "{}"},
    ]

    repaired = validate_and_repair_tool_messages(messages)
    roles = [m["role"] for m in repaired]
    assert roles == ["system", "user", "assistant", "tool"]
    assert [tc["id"] for tc in repaired[2]["tool_calls"]] == ["call_ok"]
    assert repaired[3]["tool_call_id"] == "call_ok"


def test_prune_messages_never_splits_tool_call_pairs():
    messages = [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "old user " * 50},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "search_restaurants", "arguments": "{}"}}],
        },
        {"role": "tool", "tool_call_id": "call_1", "content": "data " * 100},
        {"role": "user", "content": "latest question"},
    ]

    pruned = prune_messages_by_tokens(messages, max_tokens=120)
    repaired = validate_and_repair_tool_messages(pruned)
    assert len(repaired) == len(pruned), "Pruning left an orphaned or mismatched tool message!"
    assert pruned[0]["role"] == "system"
    assert pruned[-1]["content"] == "latest question"


def test_prune_preserves_current_user_question_and_latest_menu_tool_result():
    messages = [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "old turn " * 60},
        {"role": "assistant", "content": "old reply " * 60},
        {"role": "user", "content": "Show me the menu for Dosa Darbar 58"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "call_search", "type": "function", "function": {"name": "search_restaurants", "arguments": "{}"}}],
        },
        {"role": "tool", "tool_call_id": "call_search", "content": "restaurant list " * 200},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "call_menu", "type": "function", "function": {"name": "get_menu", "arguments": '{"restaurant_id":"R058"}'}}],
        },
        {"role": "tool", "tool_call_id": "call_menu", "content": "Dosa Darbar 58 menu dishes " * 40},
    ]

    pruned = prune_messages_by_tokens(messages, max_tokens=500)
    roles = [m["role"] for m in pruned]
    assert roles[0] == "system"
    assert any(m.get("role") == "user" and "Dosa Darbar 58" in m.get("content", "") for m in pruned), (
        f"Latest user message was dropped during pruning! Remaining roles: {roles}"
    )
    assert pruned[-1]["role"] == "tool" and pruned[-1]["tool_call_id"] == "call_menu"


def test_groq_service_format_tool_result_message():
    msg = format_tool_result_message("call_xyz", '{"ok": true}')
    assert msg == {
        "role": "tool",
        "tool_call_id": "call_xyz",
        "content": '{"ok": true}',
    }

    with pytest.raises(ValueError):
        format_tool_result_message("", "result")

    conv = build_conversation_messages("sys", [
        {"role": "user", "content": "hi"},
        {"role": "tool", "content": "orphan"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "view_cart", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok"},
    ])
    assert [m["role"] for m in conv] == ["system", "user", "assistant", "tool"]


# ==================================================
# 2. DIETARY, ALLERGEN & MENU FILTERING TESTS
# ==================================================

def test_menu_filter_handles_eggetarian_and_jain():
    dishes = [
        {"name": "Paneer Jain", "veg_type": "veg", "jain_friendly": True, "allergens": [], "price": 200},
        {"name": "Paneer Onion", "veg_type": "veg", "jain_friendly": False, "allergens": ["dairy"], "price": 220},
        {"name": "Egg Curry", "veg_type": "egg", "jain_friendly": False, "allergens": ["egg"], "price": 180},
        {"name": "Chicken Curry", "veg_type": "nonveg", "jain_friendly": False, "allergens": [], "price": 250},
    ]

    egg_filtered = filter_menu_dishes(dishes, diet="eggetarian")
    assert [d["name"] for d in egg_filtered] == ["Paneer Jain", "Paneer Onion", "Egg Curry"]

    jain_filtered = filter_menu_dishes(dishes, diet="jain")
    assert [d["name"] for d in jain_filtered] == ["Paneer Jain"]

    allergen_filtered = filter_menu_dishes(dishes, allergens=["Dairy", "EGG"])
    assert [d["name"] for d in allergen_filtered] == ["Paneer Jain", "Chicken Curry"]


def test_search_restaurants_by_menu_excludes_all_allergens():
    """Verify allergen loop bug is fixed: ALL allergens must be excluded, not just the last one."""
    sample = database.dishes.find_one({"allergens": {"$in": ["peanut"]}}, {"_id": 0})
    assert sample is not None
    rest = database.restaurants.find_one({"id": sample["restaurant_id"]}, {"_id": 0})
    assert rest is not None

    results = search_restaurants_by_menu(
        city=rest["city"],
        dish_names=[sample["name"]],
        allergens=["peanut", "shellfish"],
        only_open=False,
    )
    # The restaurant could only appear if it has a DIFFERENT dish with the exact same name without peanut/shellfish
    for r in results:
        if r["restaurant_id"] == rest["id"]:
            matching = list(database.dishes.find({
                "restaurant_id": rest["id"],
                "name": sample["name"],
                "allergens": {"$nin": ["peanut", "shellfish"]},
            }))
            assert len(matching) > 0


# ==================================================
# 3. API, ORDER HISTORY, ADMIN, NOTIFICATIONS TESTS
# ==================================================

def test_order_lifecycle_history_notifications_and_admin_rbac():
    client = TestClient(app)
    regular_id = "test-reg-user-regression-001"
    admin_id = "test-admin-user-regression-001"
    _cleanup_user(regular_id)
    _cleanup_user(admin_id)

    try:
        reg_token = _make_user(regular_id, city="Hyderabad", diet="veg", budget=500, role="user")
        admin_token = _make_user(admin_id, city="Hyderabad", diet="veg", budget=500, role="admin")
        reg_headers = {"Authorization": f"Bearer {reg_token}"}
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # Find a real open Hyderabad veg dish without allergens
        hyd_rest = None
        veg_dish = None
        for r in database.restaurants.find({"city": "Hyderabad", "is_open": True}, {"_id": 0}):
            d = database.dishes.find_one({
                "restaurant_id": r["id"],
                "veg_type": "veg",
                "allergens": [],
            }, {"_id": 0})
            if d:
                hyd_rest = r
                veg_dish = d
                break
        assert hyd_rest is not None and veg_dish is not None

        # Invalid quantity rejected
        bad_qty = client.post("/api/cart/add", headers=reg_headers, json={"dish_id": veg_dish["id"], "quantity": 0})
        assert bad_qty.status_code == 422

        # Add real dish -> preview -> place
        add_res = client.post("/api/cart/add", headers=reg_headers, json={"dish_id": veg_dish["id"], "quantity": 2})
        assert add_res.status_code == 200
        assert add_res.json()["cart"]["total"] == round(veg_dish["price"] * 2, 2)

        preview_res = client.post("/api/orders/preview", headers=reg_headers)
        assert preview_res.status_code == 200
        conf_id = preview_res.json()["confirmation_id"]

        place_res = client.post("/api/orders/place", headers=reg_headers, json={"confirmation_id": conf_id})
        assert place_res.status_code == 200
        order_id = place_res.json()["orders"][0]["order_id"]

        # Order history must populate restaurants & items (not empty array!)
        hist_res = client.get("/api/orders/history", headers=reg_headers)
        assert hist_res.status_code == 200
        history = hist_res.json()
        assert len(history) == 1
        assert history[0]["order_id"] == order_id
        assert history[0]["items_count"] == 2
        assert len(history[0]["restaurants"]) == 1
        assert history[0]["restaurants"][0]["restaurant_name"] == hyd_rest["name"]

        # Notification created for placed order
        notif_res = client.get("/api/notifications", headers=reg_headers)
        assert notif_res.status_code == 200
        notifs = notif_res.json()
        assert len(notifs) >= 1
        assert notifs[0]["type"] == "order_placed"
        assert notifs[0]["read"] is False

        # Mark notification read
        read_res = client.post(f"/api/notifications/{notifs[0]['id']}/read", headers=reg_headers)
        assert read_res.status_code == 200
        notifs_after = client.get("/api/notifications", headers=reg_headers).json()
        assert notifs_after[0]["read"] is True

        # Simulate order advancing to ACCEPTED
        database.orders.update_one(
            {"order_id": order_id},
            {"$set": {"created_at": datetime.now(timezone.utc) - timedelta(seconds=45)}},
        )
        update_order_statuses()
        track_res = client.get(f"/api/orders/track/{order_id}", headers=reg_headers)
        assert track_res.status_code == 200
        assert track_res.json()["status"] == "ACCEPTED"

        # Cancel eligible order
        cancel_res = client.post(f"/api/orders/cancel/{order_id}", headers=reg_headers)
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "CANCELLED"

        # Cancelling again must be rejected
        cancel_again = client.post(f"/api/orders/cancel/{order_id}", headers=reg_headers)
        assert cancel_again.status_code == 400

        # Admin RBAC: regular user MUST get 403 on /api/admin/orders, /stats, /health
        assert client.get("/api/admin/health", headers=reg_headers).status_code == 403
        assert client.get("/api/admin/stats", headers=reg_headers).status_code == 403
        assert client.get("/api/admin/orders", headers=reg_headers).status_code == 403

        # Admin user MUST get 200 and valid JSON (no ObjectId crash!)
        admin_orders = client.get("/api/admin/orders", headers=admin_headers)
        assert admin_orders.status_code == 200
        assert admin_orders.json()["is_admin"] is True
        admin_stats = client.get("/api/admin/stats", headers=admin_headers)
        assert admin_stats.status_code == 200
        assert admin_stats.json()["total_orders"] >= 1
    finally:
        _cleanup_user(regular_id)
        _cleanup_user(admin_id)
