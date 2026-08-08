from fastapi import APIRouter, Request, Response, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth import AuthService
from app.database import get_db
from app.config import settings
from app.models import (
    LoginRequest, LoginResponse, RegisterRequest,
    RefreshTokenRequest
)
from app.middleware.rate_limit import rate_limit_dependency
import uuid
import logging

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
security = HTTPBearer()
logger = logging.getLogger(__name__)

@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    response: Response,
    data: RegisterRequest,
    db=Depends(get_db),
    rate_limit=Depends(rate_limit_dependency)
):
    """Register a new restaurant and owner"""
    
    # Check if restaurant exists
    existing = await db.fetch_one(
        "SELECT id FROM restaurants WHERE email = $1 AND deleted_at IS NULL",
        data.email
    )
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A restaurant with this email already exists"
        )
    
    # Create restaurant
    restaurant = await db.fetch_one(
        """
        INSERT INTO restaurants (
            business_name, email, phone,
            subscription_plan, settings
        ) VALUES ($1, $2, $3, 'free',
            jsonb_build_object(
                'theme', 'light',
                'primary_color', '#2563EB',
                'business_hours', '{"monday":"09:00-22:00","tuesday":"09:00-22:00","wednesday":"09:00-22:00","thursday":"09:00-22:00","friday":"09:00-23:00","saturday":"10:00-23:00","sunday":"10:00-21:00"}'
            )
        )
        RETURNING id, business_name, email, subscription_plan
        """,
        data.business_name,
        data.email,
        data.phone
    )
    
    if not restaurant:
        raise HTTPException(status_code=500, detail="Failed to create restaurant")
    
    # Create user (owner)
    password_hash = AuthService.hash_password(data.password)
    
    user = await db.fetch_one(
        """
        INSERT INTO users (
            restaurant_id, email, password_hash, full_name, role, email_verified
        ) VALUES ($1, $2, $3, $4, 'owner', TRUE)
        RETURNING id, restaurant_id, email, full_name, role
        """,
        restaurant['id'],
        data.email,
        password_hash,
        data.full_name
    )
    
    if not user:
        raise HTTPException(status_code=500, detail="Failed to create user")
    
    # Generate tokens
    access_token = AuthService.create_access_token(
        user_id=str(user['id']),
        restaurant_id=str(user['restaurant_id']),
        role=user['role']
    )
    
    refresh_token = AuthService.create_refresh_token(str(user['id']))
    
    # Set cookies
    cookie_kwargs = {
        "httponly": True,
        "secure": settings.COOKIE_SECURE,
        "samesite": "strict",
        "domain": settings.COOKIE_DOMAIN,
        "path": "/"
    }
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **cookie_kwargs
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        **cookie_kwargs
    )
    
    return LoginResponse(
        user_id=user['id'],
        restaurant_id=user['restaurant_id'],
        role=user['role'],
        full_name=user['full_name'],
        email=user['email'],
        business_name=restaurant['business_name'],
        subscription_plan=restaurant['subscription_plan']
    )

@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    response: Response,
    creds: LoginRequest,
    db=Depends(get_db),
    rate_limit=Depends(rate_limit_dependency)
):
    """Authenticate user"""
    
    user = await db.fetch_one(
        """
        SELECT u.id, u.restaurant_id, u.password_hash, u.full_name, u.role,
               r.business_name, r.subscription_plan
        FROM users u
        JOIN restaurants r ON r.id = u.restaurant_id
        WHERE u.email = $1 AND u.deleted_at IS NULL
        """,
        creds.email
    )
    
    if not user or not AuthService.verify_password(creds.password, user['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    access_token = AuthService.create_access_token(
        user_id=str(user['id']),
        restaurant_id=str(user['restaurant_id']),
        role=user['role']
    )
    
    refresh_token = AuthService.create_refresh_token(str(user['id']))
    
    cookie_kwargs = {
        "httponly": True,
        "secure": settings.COOKIE_SECURE,
        "samesite": "strict",
        "domain": settings.COOKIE_DOMAIN,
        "path": "/"
    }
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **cookie_kwargs
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        **cookie_kwargs
    )
    
    await db.execute(
        "UPDATE users SET last_login_at = NOW() WHERE id = $1",
        str(user['id'])
    )
    
    return LoginResponse(
        user_id=user['id'],
        restaurant_id=user['restaurant_id'],
        role=user['role'],
        full_name=user['full_name'],
        email=creds.email,
        business_name=user['business_name'],
        subscription_plan=user['subscription_plan']
    )

@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    db=Depends(get_db)
):
    refresh_token = request.cookies.get("refresh_token")
    
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token missing")
    
    try:
        payload = AuthService.verify_token(refresh_token, allow_refresh=True)
        user_id = payload.get("sub")
        
        user = await db.fetch_one(
            "SELECT id, restaurant_id, role FROM users WHERE id = $1 AND deleted_at IS NULL",
            uuid.UUID(user_id)
        )
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        new_access_token = AuthService.create_access_token(
            user_id=str(user['id']),
            restaurant_id=str(user['restaurant_id']),
            role=user['role']
        )
        
        response.set_cookie(
            key="access_token",
            value=new_access_token,
            max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite="strict",
            domain=settings.COOKIE_DOMAIN,
            path="/"
        )
        
        return {"message": "Token refreshed"}
        
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Refresh failed: {str(e)}")

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", domain=settings.COOKIE_DOMAIN, path="/")
    response.delete_cookie("refresh_token", domain=settings.COOKIE_DOMAIN, path="/")
    return {"message": "Logged out successfully"}

async def get_current_user(
    request: Request,
    db=Depends(get_db)
):
    access_token = request.cookies.get("access_token")
    
    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = AuthService.verify_token(access_token)
        user_id = payload.get("sub")
        restaurant_id = payload.get("restaurant_id")
        
        user = await db.fetch_one(
            "SELECT id, restaurant_id, full_name, role FROM users WHERE id = $1 AND deleted_at IS NULL",
            uuid.UUID(user_id)
        )
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Set tenant context
        request.state.restaurant_id = restaurant_id
        request.state.user_id = user_id
        request.state.role = user['role']
        
        # Set PostgreSQL session variable for RLS
        await db.execute(f"SET app.current_restaurant_id = '{restaurant_id}'")
        await db.execute(f"SET app.current_user_id = '{user_id}'")
        
        return {
            "user_id": user_id,
            "restaurant_id": restaurant_id,
            "full_name": user['full_name'],
            "role": user['role']
        }
        
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))