from fastapi import APIRouter, HTTPException, Depends
from app.database import get_db
from app.routes.auth import get_current_user
from app.models import RestaurantSettings, RestaurantSettingsUpdate
import uuid

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("/", response_model=RestaurantSettings)
async def get_settings(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    result = await db.fetch_one(
        """
        SELECT business_name, email, phone, address, timezone,
               settings->>'currency' as currency,
               settings->>'tax_rate' as tax_rate,
               settings->'business_hours' as business_hours
        FROM restaurants
        WHERE id = $1 AND deleted_at IS NULL
        """,
        uuid.UUID(restaurant_id)
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    return {
        "business_name": result['business_name'],
        "email": result['email'],
        "phone": result['phone'],
        "address": result['address'],
        "timezone": result['timezone'],
        "currency": result.get('currency', 'USD'),
        "tax_rate": float(result.get('tax_rate', 0.0)),
        "business_hours": result.get('business_hours', {})
    }

@router.patch("/", response_model=RestaurantSettings)
async def update_settings(
    updates: RestaurantSettingsUpdate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    update_fields = []
    values = []
    param_count = 2
    
    for field, value in updates.dict(exclude_unset=True).items():
        if value is not None:
            if field in ['currency', 'tax_rate']:
                update_fields.append(f"settings = settings || jsonb_build_object('{field}', ${param_count})")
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
        RETURNING business_name, email, phone, address, timezone,
                  settings->>'currency' as currency,
                  settings->>'tax_rate' as tax_rate,
                  settings->'business_hours' as business_hours
    """
    
    result = await db.fetch_one(query, *values)
    
    if not result:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    return {
        "business_name": result['business_name'],
        "email": result['email'],
        "phone": result['phone'],
        "address": result['address'],
        "timezone": result['timezone'],
        "currency": result.get('currency', 'USD'),
        "tax_rate": float(result.get('tax_rate', 0.0)),
        "business_hours": result.get('business_hours', {})
    }