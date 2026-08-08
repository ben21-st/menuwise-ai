"""API Routes Package"""

from app.routes import auth, restaurants, menu, orders, analytics, payments, embed, settings

__all__ = [
    "auth",
    "restaurants",
    "menu",
    "orders",
    "analytics",
    "payments",
    "embed",
    "settings"
]