from fastapi import APIRouter, Depends, Query, HTTPException

from app.core.dependencies import get_current_user
from app.services.restaurant_service import search_restaurants

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


@router.get("/search")
async def get_restaurants(
    cuisine: str | None = None,
    current_user: dict = Depends(get_current_user),
):
    restaurants = search_restaurants(
        city=current_user["city"],
        cuisine=cuisine,
        only_open=True,
    )

    return {
        "count": len(restaurants),
        "restaurants": restaurants,
    }


@router.get("/nearby")
async def get_nearby_restaurants(
    latitude: float = Query(..., ge=-90, le=90, description="User latitude"),
    longitude: float = Query(..., ge=-180, le=180, description="User longitude"),
    cuisine: str | None = Query(None, description="Optional cuisine filter"),
    current_user: dict = Depends(get_current_user),
):
    """
    Find restaurants near user's GPS coordinates.
    
    Returns:
    - MongoDB restaurants with verified menus (is_orderable=true)
    - OpenStreetMap discoveries (is_orderable may be false if no menu match)
    - Each restaurant includes distance_km from user location
    - Results sorted by is_orderable (true first), then distance, then rating
    
    Markers show source (MongoDB=green, OpenStreetMap=blue)
    Orderability depends on actual MongoDB menu availability, not source.
    """
    
    if latitude is None or longitude is None:
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude are required."
        )
    
    if not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=400,
            detail="Invalid latitude. Must be between -90 and 90."
        )
    
    if not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=400,
            detail="Invalid longitude. Must be between -180 and 180."
        )
    
    try:
        restaurants = search_restaurants(
            city=current_user["city"],
            cuisine=cuisine,
            only_open=True,
            latitude=latitude,
            longitude=longitude,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    
    return {
        "count": len(restaurants),
        "user_location": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "restaurants": restaurants,
    }