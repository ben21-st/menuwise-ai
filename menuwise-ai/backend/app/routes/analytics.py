from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.routes.auth import get_current_user
from app.models import AnalyticsResponse, RevenueStats, CategoryStats, DailyTrend
import uuid
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/", response_model=AnalyticsResponse)
async def get_analytics(
    days: int = Query(30, ge=1, le=365),
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    restaurant_id = current_user['restaurant_id']
    restaurant_uuid = uuid.UUID(restaurant_id)
    
    start_date = datetime.now().date() - timedelta(days=days)
    
    # Revenue stats
    total_revenue = await db.fetch_val(
        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        """,
        restaurant_uuid
    )
    
    today = datetime.now().date()
    today_revenue = await db.fetch_val(
        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        AND created_at::date = CURRENT_DATE
        """,
        restaurant_uuid
    )
    
    week_start = today - timedelta(days=7)
    week_revenue = await db.fetch_val(
        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        AND created_at >= $2
        """,
        restaurant_uuid,
        week_start
    )
    
    month_start = today - timedelta(days=30)
    month_revenue = await db.fetch_val(
        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        AND created_at >= $2
        """,
        restaurant_uuid,
        month_start
    )
    
    order_count = await db.fetch_val(
        """
        SELECT COUNT(*)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        """,
        restaurant_uuid
    )
    
    avg_order_value = await db.fetch_val(
        """
        SELECT COALESCE(AVG(total_amount), 0)
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        """,
        restaurant_uuid
    )
    
    # Top selling items
    top_items = await db.fetch(
        """
        SELECT mi.name, COUNT(oi.id) as order_count, SUM(oi.quantity) as total_quantity,
               SUM(oi.quantity * oi.unit_price) as revenue
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN menu_items mi ON mi.id = oi.menu_item_id
        WHERE o.restaurant_id = $1 AND o.status NOT IN ('cancelled')
        GROUP BY mi.name
        ORDER BY total_quantity DESC
        LIMIT 5
        """,
        restaurant_uuid
    )
    
    # Category distribution
    categories = await db.fetch(
        """
        SELECT mi.category, COUNT(oi.id) as order_count,
               SUM(oi.quantity * oi.unit_price) as revenue
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN menu_items mi ON mi.id = oi.menu_item_id
        WHERE o.restaurant_id = $1 AND o.status NOT IN ('cancelled')
        GROUP BY mi.category
        ORDER BY order_count DESC
        """,
        restaurant_uuid
    )
    
    # Daily trend
    daily_trend = await db.fetch(
        """
        SELECT DATE(created_at) as date, COALESCE(SUM(total_amount), 0) as revenue,
               COUNT(*) as orders
        FROM orders
        WHERE restaurant_id = $1 AND status NOT IN ('cancelled')
        AND created_at >= $2
        GROUP BY DATE(created_at)
        ORDER BY date
        """,
        restaurant_uuid,
        start_date
    )
    
    return AnalyticsResponse(
        revenue=RevenueStats(
            total_revenue=float(total_revenue or 0),
            today_revenue=float(today_revenue or 0),
            week_revenue=float(week_revenue or 0),
            month_revenue=float(month_revenue or 0),
            average_order_value=float(avg_order_value or 0),
            order_count=int(order_count or 0)
        ),
        top_selling_items=[dict(item) for item in top_items],
        category_distribution=[
            CategoryStats(
                category=item['category'],
                count=int(item['order_count']),
                revenue=float(item['revenue'] or 0)
            )
            for item in categories
        ],
        daily_trend=[
            DailyTrend(
                date=str(item['date']),
                revenue=float(item['revenue']),
                orders=int(item['orders'])
            )
            for item in daily_trend
        ]
    )