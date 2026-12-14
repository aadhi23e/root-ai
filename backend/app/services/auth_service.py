import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserRegisterRequest

logger = logging.getLogger(__name__)


def register_user(
    session: Session,
    data: UserRegisterRequest,
) -> User:
    """Create a new user account."""

    existing_user = session.scalar(select(User).where(User.email == data.email))

    if existing_user is not None:
        raise ConflictError(
            "An account with this email already exists.",
            "email_already_registered",
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        display_name=data.display_name,
    )

    try:
        session.add(user)
        session.commit()
        session.refresh(user)
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError(
            "An account with this email already exists.",
            "email_already_registered",
        ) from exc

    logger.info("User account registered: user_id=%s", user.id)

    return user


def authenticate_user(
    session: Session,
    data: LoginRequest,
) -> TokenResponse:
    """Authenticate a user and create an access token."""

    user = session.scalar(select(User).where(User.email == data.email))

    if user is None or not verify_password(data.password, user.password_hash):
        raise AuthenticationError()

    if not user.is_active:
        raise AuthenticationError()

    user.last_login_at = datetime.now(UTC)
    session.commit()

    access_token = create_access_token(str(user.id))

    logger.info("User authenticated: user_id=%s", user.id)

    return TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )
