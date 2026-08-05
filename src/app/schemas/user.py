"""
User Schemas
Pydantic models for request/response validation
"""

from typing import Optional
from enum import Enum
from pydantic import BaseModel, EmailStr, Field


class UserRole(str, Enum):
    """User roles for authorization"""

    SUPER_ADMIN = "SUPER_ADMIN"  # Platform admin
    TENANT_ADMIN = "TENANT_ADMIN"  # Store owner
    MANAGER = "MANAGER"  # Store manager
    STAFF = "STAFF"  # Staff member
    CUSTOMER = "CUSTOMER"  # Customer


class UserInfo(BaseModel):
    """User information from JWT"""

    user_id: str = Field(..., description="Unique user ID from Cognito")
    email: EmailStr = Field(..., description="User email")
    tenant_id: str = Field(..., description="Tenant identifier")
    role: UserRole = Field(..., description="User role")
    store_name: Optional[str] = Field(None, description="Store name")
    verified: bool = Field(default=False, description="Email verified")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "12345",
                "email": "admin@coffee.com",
                "tenant_id": "coffee-corner",
                "role": "TENANT_ADMIN",
                "store_name": "Coffee Corner",
                "verified": True,
            }
        }


class RequestContext(BaseModel):
    """Request context with user and tenant info"""

    user: UserInfo
    tenant_id: str = Field(..., description="Tenant from JWT")
    correlation_id: Optional[str] = Field(None, description="Request correlation ID")

    class Config:
        json_schema_extra = {
            "example": {
                "user": {
                    "user_id": "12345",
                    "email": "admin@coffee.com",
                    "tenant_id": "coffee-corner",
                    "role": "TENANT_ADMIN",
                },
                "tenant_id": "coffee-corner",
                "correlation_id": "abc123",
            }
        }


class TokenResponse(BaseModel):
    """Token response after login"""

    access_token: str
    id_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "Bearer"

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGc...",
                "id_token": "eyJhbGc...",
                "refresh_token": "eyJhbGc...",
                "expires_in": 3600,
                "token_type": "Bearer",
            }
        }


class LoginRequest(BaseModel):
    """User login request"""

    username: EmailStr = Field(..., description="Email address")
    password: str = Field(..., description="Password", min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "username": "admin@coffee.com",
                "password": "SecurePassword123!",
            }
        }


class CreateUserRequest(BaseModel):
    """Create new user request"""

    email: EmailStr = Field(..., description="User email")
    temporary_password: str = Field(..., description="Temporary password")
    tenant_id: str = Field(..., description="Tenant identifier")
    role: UserRole = Field(..., description="User role")
    store_name: Optional[str] = Field(None, description="Store name")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "manager@coffee.com",
                "temporary_password": "TempPassword123!",
                "tenant_id": "coffee-corner",
                "role": "MANAGER",
                "store_name": "Coffee Corner",
            }
        }


class CreateUserResponse(BaseModel):
    """Create user response"""

    user_id: str = Field(..., description="Created user ID")
    email: str = Field(..., description="User email")
    tenant_id: str = Field(..., description="Tenant ID")
    temporary_password: str = Field(..., description="Temporary password to share")
    message: str = Field(default="User created. Password must be changed on first login.")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "abc123",
                "email": "manager@coffee.com",
                "tenant_id": "coffee-corner",
                "temporary_password": "TempPassword123!",
                "message": "User created. Password must be changed on first login.",
            }
        }
