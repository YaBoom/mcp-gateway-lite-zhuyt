"""
Authentication and Authorization Module
=======================================

Provides JWT-based authentication and role-based access control.
"""

import os
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from enum import Enum

from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from mcp_gateway_lite.config import AuthConfig


class Permission(str, Enum):
    """Permission levels"""
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


class TokenData(BaseModel):
    """JWT token payload data"""
    sub: str = Field(..., description="Subject (user/client ID)")
    permissions: List[str] = Field(default_factory=list, description="Granted permissions")
    exp: Optional[datetime] = Field(None, description="Expiration time")
    iat: Optional[datetime] = Field(None, description="Issued at time")


class User(BaseModel):
    """User model"""
    user_id: str
    username: str
    permissions: List[str]
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)


class AuthManager:
    """
    Authentication and Authorization Manager
    
    Supports:
    - JWT token authentication
    - API key authentication
    - Role-based access control (RBAC)
    """
    
    def __init__(self, config: AuthConfig):
        self.config = config
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.security = HTTPBearer(auto_error=False)
        self.api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
        
        # In-memory user storage (replace with database in production)
        self._users: Dict[str, User] = {}
        self._api_keys: Dict[str, User] = {}
        
        # Initialize from config
        self._init_from_config()
    
    def _init_from_config(self):
        """Initialize API keys from configuration"""
        for api_key, permissions in self.config.api_keys.items():
            user = User(
                user_id=f"apikey_{api_key[:8]}",
                username=api_key,
                permissions=permissions
            )
            self._api_keys[api_key] = user
    
    def create_access_token(
        self, 
        user_id: str, 
        permissions: List[str],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create a JWT access token"""
        if expires_delta is None:
            expires_delta = timedelta(minutes=self.config.access_token_expire_minutes)
        
        expire = datetime.utcnow() + expires_delta
        now = datetime.utcnow()
        
        to_encode = {
            "sub": user_id,
            "permissions": permissions,
            "exp": expire,
            "iat": now
        }
        
        encoded_jwt = jwt.encode(
            to_encode, 
            self.config.jwt_secret, 
            algorithm=self.config.jwt_algorithm
        )
        return encoded_jwt
    
    def decode_token(self, token: str) -> Optional[TokenData]:
        """Decode and validate a JWT token"""
        try:
            payload = jwt.decode(
                token, 
                self.config.jwt_secret, 
                algorithms=[self.config.jwt_algorithm]
            )
            return TokenData(**payload)
        except JWTError:
            return None
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def hash_password(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)
    
    def generate_api_key(self) -> str:
        """Generate a secure API key"""
        return f"mcp_{secrets.token_urlsafe(32)}"
    
    def create_user(
        self, 
        username: str, 
        password: str, 
        permissions: List[str]
    ) -> User:
        """Create a new user with password"""
        user_id = f"user_{secrets.token_urlsafe(8)}"
        user = User(
            user_id=user_id,
            username=username,
            permissions=permissions
        )
        self._users[username] = user
        return user
    
    def add_api_key(
        self, 
        user_id: str, 
        permissions: List[str]
    ) -> str:
        """Generate and add a new API key for a user"""
        api_key = self.generate_api_key()
        user = User(
            user_id=user_id,
            username=api_key[:16],
            permissions=permissions
        )
        self._api_keys[api_key] = user
        return api_key
    
    async def authenticate(
        self, 
        credentials: Optional[HTTPAuthorizationCredentials] = Security(HTTPBearer(auto_error=False)),
        api_key: Optional[str] = Security(APIKeyHeader(name="X-API-Key", auto_error=False))
    ) -> User:
        """
        Authenticate a request using either JWT token or API key.
        
        Raises HTTPException if authentication fails.
        """
        if not self.config.enabled:
            # Authentication disabled - return admin user
            return User(user_id="anonymous", username="anonymous", permissions=["read", "write", "admin"])
        
        # Try API key first
        if api_key and api_key in self._api_keys:
            return self._api_keys[api_key]
        
        # Try JWT token
        if credentials:
            token_data = self.decode_token(credentials.credentials)
            if token_data:
                user = User(
                    user_id=token_data.sub,
                    username=token_data.sub,
                    permissions=token_data.permissions
                )
                return user
        
        # Authentication failed
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    def check_permission(self, user: User, required_permission: Permission) -> bool:
        """Check if user has required permission"""
        return required_permission.value in user.permissions
    
    def require_permission(self, user: User, required_permission: Permission):
        """Require specific permission, raise HTTPException if not granted"""
        if not self.check_permission(user, required_permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required: {required_permission.value}"
            )
        return True


# Dependency for FastAPI
def get_auth_manager(config: AuthConfig) -> AuthManager:
    """Get authentication manager instance"""
    return AuthManager(config)
