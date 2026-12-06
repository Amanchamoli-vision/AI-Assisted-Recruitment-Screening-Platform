# app/api/v1/endpoints/auth.py — Authentication Endpoints
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_db, require_authenticated_user
from app.core.security import verify_password, create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse
from app.schemas.common import APIResponse

router = APIRouter()

@router.post("/login", response_model=APIResponse[TokenResponse])
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """Authenticates administrator/recruiter and generates signed JWT token."""
    user = db.query(User).filter(
        (User.username == login_data.username) | (User.email == login_data.username)
    ).first()

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is deactivated.",
        )

    user.last_login = datetime.utcnow()
    db.commit()

    token = create_access_token(data={"sub": user.username, "role": user.role})
    user_resp = UserResponse(
        user_uuid=user.user_uuid,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active
    )

    return APIResponse(
        success=True,
        message="Authentication successful",
        data=TokenResponse(
            access_token=token,
            expires_in=60 * 24 * 60,
            user=user_resp
        )
    )

@router.get("/me", response_model=APIResponse[UserResponse])
def get_current_user_profile(user: User = Depends(require_authenticated_user)):
    """Retrieves profile of currently authenticated user."""
    return APIResponse(
        success=True,
        message="Profile retrieved",
        data=UserResponse(
            user_uuid=user.user_uuid,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active
        )
    )

