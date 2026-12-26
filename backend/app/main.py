
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from apscheduler.schedulers.background import BackgroundScheduler
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging

from app.api.auth import router as auth_router
from app.api.restaurants import router as restaurants_router
from app.api.menu import router as menu_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.order_history import router as order_history_router
from app.api.ai import router as ai_router
from app.api.search import router as search_router
from app.api.admin import router as admin_router
from app.api.notifications import router as notifications_router

from app.core.dependencies import get_current_user
from app.database.connection import check_database_connection

from app.services.order_simulator import update_order_statuses
from app.mcp.server import mcp_server

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform using MCP and SearXNG",
    version="1.0.0",
)


# Global exception handler to prevent leaking sensitive information
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch unhandled exceptions and return generic error message."""
    logger.error(f"Unhandled exception: {type(exc).__name__} - {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": "An internal error occurred. Please try again later."},
    )


limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda request, exc: JSONResponse(
    status_code=429,
    content={"error": "Rate limit exceeded. Too many requests."}
))

scheduler = BackgroundScheduler()


@app.on_event("startup")
def start_order_simulator():
    if not scheduler.running:
        scheduler.add_job(
            update_order_statuses,
            "interval",
            seconds=10,
            id="order_status_simulator",
            replace_existing=True,
            coalesce=True,
            max_instances=1,
        )
        scheduler.start()
    logger.info("Order simulator started")


@app.on_event("shutdown")
def stop_order_simulator():
    if scheduler.running:
        scheduler.shutdown(wait=False)
    
    # Close database connection gracefully
    try:
        from app.database.connection import close_database_connection
        close_database_connection()
    except Exception as error:
        logger.error(f"Error during shutdown: {error}")
    
    logger.info("Application shutdown complete")


# CORS configuration for React and MCP Inspector
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:6274",
        "http://127.0.0.1:6274",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


# Register API routers
app.include_router(auth_router)
app.include_router(restaurants_router)
app.include_router(menu_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(order_history_router)
app.include_router(ai_router)
app.include_router(search_router)
app.include_router(admin_router)
app.include_router(notifications_router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie-backend",
    }


@app.get("/database-health")
async def database_health():
    connected = check_database_connection()

    return {
        "database": "MongoDB",
        "status": "connected" if connected else "disconnected",
    }


@app.get("/api/me")
async def get_my_profile(
    current_user: dict = Depends(get_current_user),
):
    return {
        "user_id": current_user["_id"],
        "diet": current_user["diet"],
        "allergens": current_user["allergens"],
        "city": current_user["city"],
        "budget": current_user["budget"],
    }


# MCP Streamable HTTP application
mcp_app = mcp_server.streamable_http_app(
    streamable_http_path="/mcp",
    stateless_http=True,
)


original_lifespan = app.router.lifespan_context


@asynccontextmanager
async def combined_lifespan(app_instance):
    async with original_lifespan(app_instance):
        async with mcp_app.router.lifespan_context(mcp_app):
            yield


app.router.lifespan_context = combined_lifespan

app.mount("/", mcp_app)
