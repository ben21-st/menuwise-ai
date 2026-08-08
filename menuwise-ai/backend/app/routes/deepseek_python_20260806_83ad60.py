from fastapi import APIRouter, HTTPException, Depends, status, Query
from app.database import get_db
from app.models import (
    OrderCreate, OrderUpdate, OrderResponse,
    OrderStatus, PaymentStatus
)
from app.routes.auth import get_current_user
from app.services.email import send_order_confirmation
import uuid
import logging

router = APIRouter(prefix="/api/orders", tags=["Orders"])
logger = logging.getLogger(__name__)

@router.get("/", response_model=list[OrderResponse])
async def get_orders(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    query = """
        SELECT id, restaurant_id, order_number, table_number,
               customer_name, customer_email, customer_phone,
               status, total_amount, payment_method, payment_status,
               source, created_at, updated_at
        FROM orders
        WHERE restaurant_id = $1
    """
    params = [uuid.UUID(restaurant_id)]
    
    if status:
        query += " AND status = $2"
        params.append(status)
    
    query += " ORDER BY created_at DESC LIMIT $" + str(len(params) + 1) + " OFFSET $" + str(len(params) + 2)
    params.extend([limit, offset])
    
    orders_data = await db.fetch(query, *params)
    
    result = []
    for order in orders_data:
        items = await db.fetch(
            """
            SELECT oi.id, oi.menu_item_id, oi.quantity, oi.unit_price,
                   oi.special_instructions, mi.name as item_name
            FROM order_items oi
            JOIN menu_items mi ON mi.id = oi.menu_item_id
            WHERE oi.order_id = $1
            """,
            order['id']
        )
        
        result.append({
            **dict(order),
            "items": [dict(item) for item in items]
        })
    
    return result

@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order: OrderCreate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    # Calculate total and get item details
    total = 0
    for item in order.items:
        menu_item = await db.fetch_one(
            "SELECT price, name FROM menu_items WHERE id = $1 AND deleted_at IS NULL",
            uuid.UUID(item.menu_item_id)
        )
        if not menu_item:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item {item.menu_item_id} not found"
            )
        total += menu_item['price'] * item.quantity
    
    # Create order
    order_result = await db.fetch_one(
        """
        INSERT INTO orders (
            restaurant_id, table_number, customer_name, customer_email,
            customer_phone, status, total_amount, source, source_url,
            special_instructions
        ) VALUES ($1, $2, $3, $4, $5, 'pending', $6, $7, $8, $9)
        RETURNING id, restaurant_id, order_number, table_number,
                  customer_name, customer_email, customer_phone,
                  status, total_amount, payment_method, payment_status,
                  source, created_at, updated_at
        """,
        uuid.UUID(restaurant_id),
        order.table_number,
        order.customer_name,
        order.customer_email,
        order.customer_phone,
        total,
        order.source.value if order.source else "qr",
        order.source_url,
        order.special_instructions
    )
    
    # Create order items
    for item in order.items:
        menu_item = await db.fetch_one(
            "SELECT price, name FROM menu_items WHERE id = $1",
            uuid.UUID(item.menu_item_id)
        )
        
        await db.execute(
            """
            INSERT INTO order_items (
                order_id, menu_item_id, quantity, unit_price, special_instructions
            ) VALUES ($1, $2, $3, $4, $5)
            """,
            order_result['id'],
            uuid.UUID(item.menu_item_id),
            item.quantity,
            menu_item['price'],
            item.special_instructions
        )
    
    # Send email notification if customer email exists
    if order.customer_email:
        try:
            await send_order_confirmation(
                email=order.customer_email,
                order_number=order_result['order_number'],
                items=order.items,
                total=total,
                restaurant_name=current_user.get('restaurant_name', 'Restaurant')
            )
        except Exception as e:
            logger.error(f"Failed to send order confirmation email: {e}")
    
    return await get_order_by_id(str(order_result['id']), db)

async def get_order_by_id(order_id: str, db):
    order = await db.fetch_one(
        """
        SELECT id, restaurant_id, order_number, table_number,
               customer_name, customer_email, customer_phone,
               status, total_amount, payment_method, payment_status,
               source, created_at, updated_at
        FROM orders
        WHERE id = $1
        """,
        uuid.UUID(order_id)
    )
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    items = await db.fetch(
        """
        SELECT oi.id, oi.menu_item_id, oi.quantity, oi.unit_price,
               oi.special_instructions, mi.name as item_name
        FROM order_items oi
        JOIN menu_items mi ON mi.id = oi.menu_item_id
        WHERE oi.order_id = $1
        """,
        order['id']
    )
    
    return {
        **dict(order),
        "items": [dict(item) for item in items]
    }

@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: str,
    update: OrderUpdate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    
    # Build update query
    update_fields = []
    values = []
    param_count = 2
    
    if update.status:
        update_fields.append(f"status = ${param_count}")
        values.append(update.status.value if hasattr(update.status, 'value') else update.status)
        param_count += 1
    
    if update.payment_status:
        update_fields.append(f"payment_status = ${param_count}")
        values.append(update.payment_status.value if hasattr(update.payment_status, 'value') else update.payment_status)
        param_count += 1
    
    if update.table_number is not None:
        update_fields.append(f"table_number = ${param_count}")
        values.append(update.table_number)
        param_count += 1
    
    if update.customer_name is not None:
        update_fields.append(f"customer_name = ${param_count}")
        values.append(update.customer_name)
        param_count += 1
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    values.append(uuid.UUID(restaurant_id))
    values.append(uuid.UUID(order_id))
    
    query = f"""
        UPDATE orders
        SET {', '.join(update_fields)}, updated_at = NOW()
        WHERE restaurant_id = ${param_count} AND id = ${param_count + 1}
        RETURNING id, restaurant_id, order_number, table_number,
                  customer_name, customer_email, customer_phone,
                  status, total_amount, payment_method, payment_status,
                  source, created_at, updated_at
    """
    
    result = await db.fetch_one(query, *values)
    
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return await get_order_by_id(order_id, db)