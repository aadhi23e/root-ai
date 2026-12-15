from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.authentication import CurrentUser
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: UserRegisterRequest,
    session: DatabaseSession,
) -> User:
    """Register a new user account."""

    return register_user(session, data)


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    session: DatabaseSession,
) -> TokenResponse:
    """Authenticate a user and return an access token."""

    return authenticate_user(session, data)


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(user: CurrentUser) -> User:
    """Return the currently authenticated user."""

    return user
