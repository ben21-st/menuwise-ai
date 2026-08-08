import jwt
from datetime import datetime, timedelta
from passlib.context import CryptContext
from app.config import settings
import uuid
from typing import Dict, Any, Optional

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(user_id: str, restaurant_id: str, role: str) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": user_id,
            "restaurant_id": restaurant_id,
            "role": role,
            "iat": now,
            "exp": now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
            "jti": str(uuid.uuid4()),
            "type": "access"
        }
        return jwt.encode(
            payload,
            settings.get_jwt_private_key(),
            algorithm=settings.JWT_ALGORITHM
        )
    
    @staticmethod
    def create_refresh_token(user_id: str) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": user_id,
            "iat": now,
            "exp": now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
            "jti": str(uuid.uuid4()),
            "type": "refresh"
        }
        return jwt.encode(
            payload,
            settings.get_jwt_private_key(),
            algorithm=settings.JWT_ALGORITHM
        )
    
    @staticmethod
    def verify_token(token: str, allow_refresh: bool = False) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                settings.get_jwt_public_key(),
                algorithms=[settings.JWT_ALGORITHM]
            )
            
            if payload.get("type") == "refresh" and not allow_refresh:
                raise jwt.InvalidTokenError("Invalid token type")
                
            return payload
        except jwt.ExpiredSignatureError:
            raise jwt.ExpiredSignatureError("Token expired")
        except jwt.InvalidTokenError as e:
            raise jwt.InvalidTokenError(f"Invalid token: {str(e)}")