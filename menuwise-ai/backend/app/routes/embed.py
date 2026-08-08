from fastapi import APIRouter, HTTPException, Depends, Request
from app.database import get_db
from app.routes.auth import get_current_user
from app.models import EmbedSettingsUpdate, EmbedSettingsResponse
import uuid

router = APIRouter(prefix="/api/embed", tags=["Embed"])

@router.get("/settings", response_model=EmbedSettingsResponse)
async def get_embed_settings(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    result = await db.fetch_one(
        """
        SELECT * FROM embed_settings
        WHERE restaurant_id = $1
        """,
        uuid.UUID(restaurant_id)
    )
    
    if not result:
        # Create default settings
        result = await db.fetch_one(
            """
            INSERT INTO embed_settings (
                restaurant_id, enabled, allowed_domains,
                primary_color, theme, show_prices,
                show_dietary_tags, allow_ordering
            ) VALUES ($1, true, '{}', '#2563EB', 'light', true, true, true)
            RETURNING *
            """,
            uuid.UUID(restaurant_id)
        )
    
    return dict(result)

@router.patch("/settings", response_model=EmbedSettingsResponse)
async def update_embed_settings(
    updates: EmbedSettingsUpdate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    update_fields = []
    values = []
    param_count = 2
    
    for field, value in updates.dict(exclude_unset=True).items():
        if value is not None:
            update_fields.append(f"{field} = ${param_count}")
            values.append(value)
            param_count += 1
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    values.append(uuid.UUID(restaurant_id))
    
    query = f"""
        UPDATE embed_settings
        SET {', '.join(update_fields)}, updated_at = NOW()
        WHERE restaurant_id = ${param_count}
        RETURNING *
    """
    
    result = await db.fetch_one(query, *values)
    
    if not result:
        raise HTTPException(status_code=404, detail="Embed settings not found")
    
    return dict(result)

@router.get("/menu/{restaurant_id}")
async def get_embed_menu(
    restaurant_id: str,
    db=Depends(get_db)
):
    """Get menu for embedding with proper CORS headers"""
    
    # Get embed settings
    settings = await db.fetch_one(
        "SELECT * FROM embed_settings WHERE restaurant_id = $1",
        uuid.UUID(restaurant_id)
    )
    
    if settings and not settings.get('enabled', True):
        raise HTTPException(status_code=403, detail="Embed disabled")
    
    # Get menu items
    items = await db.fetch(
        """
        SELECT id, name, description, price, category,
               is_available, is_signature, dietary_tags,
               prep_time_minutes, image_url
        FROM menu_items
        WHERE restaurant_id = $1 AND is_available = true AND deleted_at IS NULL
        ORDER BY display_order ASC, category
        """,
        uuid.UUID(restaurant_id)
    )
    
    return {
        "restaurant_id": restaurant_id,
        "settings": dict(settings) if settings else None,
        "menu": [dict(item) for item in items]
    }