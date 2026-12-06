# app/schemas/auth.py — Authentication Request/Response Schemas
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class LoginRequest(BaseModel):
    username: str = Field(..., description="Username or Email")
    password: str = Field(..., description="User password")

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserResponse"

class UserResponse(BaseModel):
    user_uuid: str
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    is_active: bool

TokenResponse.model_rebuild()

