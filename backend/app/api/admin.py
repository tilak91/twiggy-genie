from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime
import logging

from app.core.dependencies import get_current_user
from app.core.security import check_admin_role
from app.database.connection import database

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


class OrderSummary(BaseModel):
    order_id: str
    checkout_id: str
    user_id: str
    total: float
    status: str
    created_at: datetime


class AdminStatsResponse(BaseModel):
    total_users: int
    total_restaurants: int
    total_orders: int
    revenue_total: float
    recent_orders: list[OrderSummary]


def verify_admin_access(user: dict) -> dict:
    """Verify user has admin role and return user."""
    return check_admin_role(user)


@router.get("/health")
async def admin_health_check(
    current_user: dict = Depends(get_current_user),
):
    """
    Admin-only health check endpoint.
    
    Requires user to have 'admin' role in MongoDB.
    """
    # Verify admin role
    verify_admin_access(current_user)
    logger.info(f"Admin health check accessed by {current_user['_id']}")
    
    return {
        "status": "healthy",
        "service": "twiggy-genie-admin",
        "admin_user": current_user["_id"],
    }


@router.get("/orders")
async def get_admin_orders(
    current_user: dict = Depends(get_current_user),
    limit: int = 50,
):
    """
    Admin-only endpoint to retrieve orders.

    Args:
        limit: Number of orders to return (1-100)
    """
    verify_admin_access(current_user)
    limit = max(1, min(limit, 100))

    query = {"admin_id": current_user["_id"]} if "admin_id" in current_user else {}
    logger.info(f"Admin {current_user['_id']} retrieving orders")

    try:
        orders = list(
            database.orders.find(query, {"_id": 0})
            .sort("created_at", -1)
            .limit(limit)
        )

        # Ensure datetimes and any nested values are JSON-safe
        serialized_orders = []
        for order in orders:
            clean = dict(order)
            for dt_field in ("created_at", "updated_at"):
                val = clean.get(dt_field)
                if isinstance(val, datetime):
                    clean[dt_field] = val.isoformat()
            serialized_orders.append(clean)

        return {
            "count": len(serialized_orders),
            "orders": serialized_orders,
            "user_id": current_user["_id"],
            "is_admin": True,
        }
    except Exception as error:
        logger.error(f"Order retrieval failed for {current_user['_id']}: {type(error).__name__}")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve orders",
        )


@router.get("/stats", response_model=AdminStatsResponse)
async def get_admin_stats(
    current_user: dict = Depends(get_current_user),
):
    """
    Admin-only dashboard stats.
    
    Returns:
    - Total user count
    - Total restaurant count
    - Total order count
    - Revenue sum
    - Last 5 recent orders
    """
    # Verify admin role
    check_admin_role(current_user)
    
    admin_id = current_user['_id']
    logger.info(f"Admin stats requested by {admin_id}")
    
    try:
        # Get total users
        total_users = database.users.count_documents({})
        
        # Get total restaurants
        total_restaurants = database.restaurants.count_documents({})
        
        # Get total orders and revenue - filter by admin's own orders only
        # (In a production system, admins should only see orders they're responsible for)
        admin_orders_query = {"admin_id": admin_id} if "admin_id" in current_user else {}
        admin_orders = list(database.orders.find(admin_orders_query))
        total_orders = len(admin_orders)
        revenue_total = sum(order.get("total", 0) for order in admin_orders)
        
        # Get recent orders (last 5) - filtered to admin's data
        recent_orders_docs = list(
            database.orders.find(admin_orders_query)
            .sort("created_at", -1)
            .limit(5)
        )
        
        recent_orders = [
            OrderSummary(
                order_id=order.get("order_id", ""),
                checkout_id=order.get("checkout_id", ""),
                user_id=order.get("user_id", ""),
                total=order.get("total", 0),
                status=order.get("status", "UNKNOWN"),
                created_at=order.get("created_at", datetime.now()),
            )
            for order in recent_orders_docs
        ]
        
        logger.debug(f"Admin stats: users={total_users}, restaurants={total_restaurants}, orders={total_orders}")
        
        return AdminStatsResponse(
            total_users=total_users,
            total_restaurants=total_restaurants,
            total_orders=total_orders,
            revenue_total=revenue_total,
            recent_orders=recent_orders,
        )
        
    except Exception as error:
        logger.error(f"Admin stats retrieval failed: {type(error).__name__}")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve admin stats",
        )
