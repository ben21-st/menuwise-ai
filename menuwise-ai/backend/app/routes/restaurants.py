from fastapi import APIRouter, HTTPException, Depends
from app.database import get_db
from app.routes.auth import get_current_user
from app.models import RestaurantResponse, RestaurantUpdate, RestaurantSettings
import uuid

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])

@router.get("/me", response_model=RestaurantResponse)
async def get_my_restaurant(
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    restaurant_id = current_user['restaurant_id']
    
    result = await db.fetch_one(
        """
        SELECT id, business_name, email, phone, address, website,
               logo_url, timezone, currency, subscription_plan,
               settings, created_at
        FROM restaurants
        WHERE id = $1 AND deleted_at IS NULL
        """,
        uuid.UUID(restaurant_id)
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    return dict(result)

@router.patch("/me", response_model=RestaurantResponse)
async def update_my_restaurant(
    updates: RestaurantUpdate,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    restaurant_id = current_user['restaurant_id']
    
    update_fields = []
    values = []
    param_count = 2
    
    for field, value in updates.dict(exclude_unset=True).items():
        if value is not None:
            if field == 'settings':
                update_fields.append(f"{field} = ${param_count}::jsonb")
            else:
                update_fields.append(f"{field} = ${param_count}")
            values.append(value)
            param_count += 1
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    values.append(uuid.UUID(restaurant_id))
    
    query = f"""
        UPDATE restaurants
        SET {', '.join(update_fields)}, updated_at = NOW()
        WHERE id = ${param_count} AND deleted_at IS NULL
        RETURNING id, business_name, email, phone, address, website,
                  logo_url, timezone, currency, subscription_plan,
                  settings, created_at
    """
    
    result = await db.fetch_one(query, *values)
    
    if not result:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    return dict(result)