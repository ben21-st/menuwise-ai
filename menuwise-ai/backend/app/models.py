from pydantic import BaseModel, EmailStr, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum

# ============================================
# AUTH MODELS
# ============================================

class UserRole(str, Enum):
    OWNER = "owner"
    MANAGER = "manager"
    STAFF = "staff"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)

class RegisterRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    full_name: str = Field(min_length=2, max_length=100)
    phone: Optional[str] = None

class LoginResponse(BaseModel):
    user_id: UUID
    restaurant_id: UUID
    role: str
    full_name: str
    email: EmailStr
    business_name: str
    subscription_plan: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# ============================================
# RESTAURANT MODELS
# ============================================

class RestaurantSettings(BaseModel):
    theme: str = "light"
    primary_color: str = "#2563EB"
    business_hours: Dict[str, str] = {
        "monday": "09:00-22:00",
        "tuesday": "09:00-22:00",
        "wednesday": "09:00-22:00",
        "thursday": "09:00-22:00",
        "friday": "09:00-23:00",
        "saturday": "10:00-23:00",
        "sunday": "10:00-21:00"
    }

class RestaurantResponse(BaseModel):
    id: UUID
    business_name: str
    email: EmailStr
    phone: Optional[str]
    address: Optional[str]
    website: Optional[str]
    logo_url: Optional[str]
    timezone: str
    currency: str
    subscription_plan: str
    settings: RestaurantSettings
    created_at: datetime

class RestaurantUpdate(BaseModel):
    business_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None
    timezone: Optional[str] = None
    currency: Optional[str] = None
    settings: Optional[RestaurantSettings] = None

# ============================================
# MENU MODELS
# ============================================

class MenuItemBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    price: float = Field(gt=0, le=9999.99)
    category: str = Field(min_length=1, max_length=50)
    prep_time_minutes: int = Field(default=15, ge=1, le=180)
    is_available: bool = True
    is_signature: bool = False
    dietary_tags: List[str] = []
    ingredients: List[str] = []
    image_url: Optional[str] = None
    display_order: int = 0

class MenuItemCreate(MenuItemBase):
    pass

class MenuItemUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0, le=9999.99)
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    prep_time_minutes: Optional[int] = Field(None, ge=1, le=180)
    is_available: Optional[bool] = None
    is_signature: Optional[bool] = None
    dietary_tags: Optional[List[str]] = None
    ingredients: Optional[List[str]] = None
    image_url: Optional[str] = None
    display_order: Optional[int] = None

class MenuItemResponse(MenuItemBase):
    id: UUID
    restaurant_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ============================================
# ORDER MODELS
# ============================================

class OrderStatus(str, Enum):
    PENDING = "pending"
    PREPARING = "preparing"
    READY = "ready"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"

class OrderSource(str, Enum):
    QR = "qr"
    EMBED = "embed"
    WEBSITE = "website"
    DIRECT = "direct"

class OrderItemBase(BaseModel):
    menu_item_id: UUID
    quantity: int = Field(ge=1, le=100)
    special_instructions: Optional[str] = None

class OrderCreate(BaseModel):
    table_number: Optional[str] = None
    customer_name: Optional[str] = None
    customer_email: Optional[EmailStr] = None
    customer_phone: Optional[str] = None
    items: List[OrderItemBase]
    special_instructions: Optional[str] = None
    source: OrderSource = OrderSource.QR
    source_url: Optional[str] = None

class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    payment_status: Optional[PaymentStatus] = None
    table_number: Optional[str] = None
    customer_name: Optional[str] = None

class OrderItemResponse(BaseModel):
    id: UUID
    menu_item_id: UUID
    quantity: int
    unit_price: float
    special_instructions: Optional[str]
    item_name: Optional[str] = None

class OrderResponse(BaseModel):
    id: UUID
    restaurant_id: UUID
    order_number: str
    table_number: Optional[str]
    customer_name: Optional[str]
    customer_email: Optional[str]
    customer_phone: Optional[str]
    status: str
    total_amount: float
    payment_method: Optional[str]
    payment_status: str
    source: str
    items: List[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

# ============================================
# PAYMENT MODELS
# ============================================

class PaymentInitializeRequest(BaseModel):
    amount: float
    items: List[Dict[str, Any]]
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    customer_name: Optional[str] = None

class PaymentInitializeResponse(BaseModel):
    status: str
    checkout_url: str
    tx_ref: str
    order_id: str

class PaymentVerifyResponse(BaseModel):
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None

# ============================================
# AI MODELS
# ============================================

class AIRecommendationRequest(BaseModel):
    mood: str = Field(pattern='^(adventurous|comforting|light)$')
    dietary_restrictions: Optional[List[str]] = None

class AIRecommendationResponse(BaseModel):
    reordered_menu: List[MenuItemResponse]
    suggested_upsells: Optional[List[MenuItemResponse]]

# ============================================
# ANALYTICS MODELS
# ============================================

class RevenueStats(BaseModel):
    total_revenue: float
    today_revenue: float
    week_revenue: float
    month_revenue: float
    average_order_value: float
    order_count: int

class DailyTrend(BaseModel):
    date: str
    revenue: float
    orders: int

class CategoryStats(BaseModel):
    category: str
    count: int
    revenue: float

class AnalyticsResponse(BaseModel):
    revenue: RevenueStats
    top_selling_items: List[Dict[str, Any]]
    category_distribution: List[CategoryStats]
    daily_trend: List[DailyTrend]

# ============================================
# EMBED SETTINGS
# ============================================

class EmbedSettingsUpdate(BaseModel):
    enabled: Optional[bool] = None
    allowed_domains: Optional[List[str]] = None
    primary_color: Optional[str] = None
    theme: Optional[str] = None
    show_prices: Optional[bool] = None
    show_dietary_tags: Optional[bool] = None
    allow_ordering: Optional[bool] = None
    custom_css: Optional[str] = None

class EmbedSettingsResponse(BaseModel):
    enabled: bool
    allowed_domains: List[str]
    primary_color: str
    theme: str
    show_prices: bool
    show_dietary_tags: bool
    allow_ordering: bool
    custom_css: Optional[str]