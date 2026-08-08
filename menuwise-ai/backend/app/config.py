import os
from typing import List, Optional, Dict, Any
from pydantic_settings import BaseSettings
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
import json

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    
    # JWT
    JWT_PRIVATE_KEY: str
    JWT_PUBLIC_KEY: str
    JWT_ALGORITHM: str = "RS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Encryption
    ENCRYPTION_KEY: str
    
    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_ORG_ID: Optional[str] = None
    
    # Redis
    REDIS_URL: str
    
    # Chapa
    CHAPA_SECRET_KEY: str
    CHAPA_PUBLIC_KEY: str
    CHAPA_WEBHOOK_SECRET: str
    
    # Security
    COOKIE_SECURE: bool = False
    COOKIE_DOMAIN: str = "localhost"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Frontend
    FRONTEND_URL: str = "http://localhost:3000"
    ADMIN_URL: str = "http://localhost:3000/admin"
    EMBED_URL: str = "http://localhost:3000/embed"
    
    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    
    # Maintenance
    MAINTENANCE_MODE: bool = False
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

    def get_jwt_private_key(self):
        return serialization.load_pem_private_key(
            self.JWT_PRIVATE_KEY.encode(),
            password=None,
            backend=default_backend()
        )
    
    def get_jwt_public_key(self):
        return serialization.load_pem_public_key(
            self.JWT_PUBLIC_KEY.encode(),
            backend=default_backend()
        )

settings = Settings()