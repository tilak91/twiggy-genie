
from datetime import datetime, timezone
import logging

from app.database.connection import database

logger = logging.getLogger(__name__)

ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]

STATUS_MESSAGES = {
    "ACCEPTED": "Your order from {restaurant} has been accepted.",
    "PREPARING": "Your order from {restaurant} is being prepared.",
    "OUT_FOR_DELIVERY": "Your order from {restaurant} is out for delivery.",
    "DELIVERED": "Your order from {restaurant} has been delivered!",
}


def update_order_statuses():
    if database is None:
        logger.warning("Order simulator skipped: MongoDB database is unavailable")
        return

    now = datetime.now(timezone.utc)

    orders = database.orders.find({
        "status": {"$nin": ["DELIVERED", "CANCELLED"]}
    })

    for order in orders:
        created_at = order["created_at"]

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        elapsed = (now - created_at).total_seconds()

        if elapsed < 30:
            new_status = "PLACED"
        elif elapsed < 60:
            new_status = "ACCEPTED"
        elif elapsed < 120:
            new_status = "PREPARING"
        elif elapsed < 180:
            new_status = "OUT_FOR_DELIVERY"
        else:
            new_status = "DELIVERED"

        if new_status == order.get("status"):
            continue

        result = database.orders.update_one(
            {
                "_id": order["_id"],
                "status": order["status"],
            },
            {
                "$set": {
                    "status": new_status,
                    "updated_at": now,
                }
            }
        )

        if result.modified_count == 1 and new_status in STATUS_MESSAGES:
            try:
                restaurant_label = order.get("restaurant_name") or order.get("restaurant_id") or "the restaurant"
                database.notifications.insert_one({
                    "user_id": order.get("user_id"),
                    "order_id": order.get("order_id"),
                    "type": f"order_{new_status.lower()}",
                    "message": STATUS_MESSAGES[new_status].format(restaurant=restaurant_label),
                    "read": False,
                    "created_at": now,
                })
            except Exception as exc:
                logger.warning(f"Failed to create status notification: {type(exc).__name__}")
