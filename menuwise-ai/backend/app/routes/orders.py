from fastapi import APIRouter, HTTPException, Depends, status, Query
from app.database import get_db
from app.models import (
    MenuItemCreate, MenuItemUpdate, MenuItemResponse,
    AIRecommendationRequest
)
from app.routes.auth import get_current_user
from app.services.ai_engine import AIEngine
from app.middleware.rate_limit import rate_limit_dependency
import uuid
import logging

router = APIRouter(prefix="/api/menu", tags=["Menu"])
logger = logging.getLogger(__name__)

# Public endpoint - no auth required (for embedding)
@router.get("/public/{restaurant_id}", response_model=list[MenuItemResponse])
async def get_public_menu(
    restaurant_id: str,
    db=Depends(get_db)
):
    """Public menu endpoint for embedded menus"""
    items = await db.fetch(
        """
        SELECT id, restaurant_id, category, name, description, price,
               prep_time_minutes, is_available, is_signature, dietary_tags,
               ingredients, image_url, display_order, created_at, updated_at
        FROM menu_items
        WHERE restaurant_id = $1 AND is_available = true AND deleted_at IS NULL
        ORDER BY display_order ASC, category, name
        """,
        uuid.UUID(restaurant_id)
    )
    
    return [dict(item) for item in items]

@router.get("/", response_model=list[MenuItemResponse])
async def get_menu_items(
    category: Optional[str] = None,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    query = """
        SELECT id, restaurant_id, category, name, description, price,
               prep_time_minutes, is_available, is_signature, dietary_tags,
               ingredients, image_url, display_order, created_at, updated_at
        FROM menu_items
        WHERE restaurant_id = $1 AND deleted_at IS NULL
    """
    params = [uuid.UUID(restaurant_id)]
    
    if category:
        query += " AND category = $2"
        params.append(category)
    
    query += " ORDER BY display_order ASC, category, name"
    
    items = await db.fetch(query, *params)
    return [dict(item) for item in items]

@router.post("/", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED)
async def create_menu_item(
    item: MenuItemCreate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    result = await db.fetch_one(
        """
        INSERT INTO menu_items (
            restaurant_id, category, name, description, price,
            prep_time_minutes, is_available, is_signature, dietary_tags,
            ingredients, image_url, display_order
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
        RETURNING id, restaurant_id, category, name, description, price,
                  prep_time_minutes, is_available, is_signature, dietary_tags,
                  ingredients, image_url, display_order, created_at, updated_at
        """,
        uuid.UUID(restaurant_id),
        item.category,
        item.name,
        item.description,
        item.price,
        item.prep_time_minutes,
        item.is_available,
        item.is_signature,
        item.dietary_tags,
        item.ingredients,
        item.image_url,
        item.display_order
    )
    
    return dict(result)

@router.put("/{item_id}", response_model=MenuItemResponse)
async def update_menu_item(
    item_id: str,
    updates: MenuItemUpdate,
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
    values.append(uuid.UUID(item_id))
    
    query = f"""
        UPDATE menu_items
        SET {', '.join(update_fields)}, updated_at = NOW()
        WHERE restaurant_id = ${param_count} AND id = ${param_count + 1} AND deleted_at IS NULL
        RETURNING id, restaurant_id, category, name, description, price,
                  prep_time_minutes, is_available, is_signature, dietary_tags,
                  ingredients, image_url, display_order, created_at, updated_at
    """
    
    result = await db.fetch_one(query, *values)
    
    if not result:
        raise HTTPException(status_code=404, detail="Menu item not found")
    
    return dict(result)

@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(
    item_id: str,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    result = await db.execute(
        """
        UPDATE menu_items
        SET deleted_at = NOW()
        WHERE restaurant_id = $1 AND id = $2 AND deleted_at IS NULL
        """,
        uuid.UUID(restaurant_id),
        uuid.UUID(item_id)
    )
    
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Menu item not found")

@router.patch("/{item_id}/stock")
async def toggle_stock(
    item_id: str,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    current = await db.fetch_one(
        "SELECT is_available FROM menu_items WHERE id = $1 AND restaurant_id = $2 AND deleted_at IS NULL",
        uuid.UUID(item_id),
        uuid.UUID(restaurant_id)
    )
    
    if not current:
        raise HTTPException(status_code=404, detail="Item not found")
    
    new_status = not current['is_available']
    
    await db.execute(
        """
        UPDATE menu_items
        SET is_available = $1, updated_at = NOW()
        WHERE id = $2 AND restaurant_id = $3
        """,
        new_status,
        uuid.UUID(item_id),
        uuid.UUID(restaurant_id)
    )
    
    return {"is_available": new_status}

@router.post("/recommendations", response_model=list[MenuItemResponse])
async def get_ai_recommendations(
    request: AIRecommendationRequest,
    db=Depends(get_db),
    current_user=Depends(get_current_user),
    rate_limit=Depends(rate_limit_dependency)
):
    restaurant_id = current_user['restaurant_id']
    
    items = await db.fetch(
        """
        SELECT id, name, description, price, category, is_available,
               is_signature, dietary_tags, prep_time_minutes
        FROM menu_items
        WHERE restaurant_id = $1 AND is_available = true AND deleted_at IS NULL
        """,
        uuid.UUID(restaurant_id)
    )
    
    if not items:
        return []
    
    menu_items = [dict(item) for item in items]
    
    try:
        reordered = await AIEngine.generate_dynamic_menu(
            menu_items=menu_items,
            mood=request.mood,
            dietary_restrictions=request.dietary_restrictions
        )
        
        await db.execute(
            """
            INSERT INTO ai_suggestions_log (
                restaurant_id, user_id, customer_mood, ai_response, created_at
            ) VALUES ($1, $2, $3, $4, NOW())
            """,
            uuid.UUID(restaurant_id),
            uuid.UUID(current_user['user_id']),
            request.mood,
            reordered
        )
        
        return reordered
        
    except Exception as e:
        logger.error(f"AI recommendation failed: {e}")
        return menu_items