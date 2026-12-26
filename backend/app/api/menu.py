
from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.services.menu_service import get_restaurant_menu

router = APIRouter(
    prefix="/api/menu",
    tags=["Menu"]
)


@router.get("/{restaurant_id}")
async def fetch_restaurant_menu(
    restaurant_id: str,
    current_user: dict = Depends(get_current_user),
):
    menu = get_restaurant_menu(restaurant_id)

    if menu is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if menu["restaurant"]["city"].lower() != current_user["city"].lower():
        raise HTTPException(
            status_code=403,
            detail="This restaurant is outside your registered city"
        )

    return menu
