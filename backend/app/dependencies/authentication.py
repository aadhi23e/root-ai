from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.db.models.user import User
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)

DatabaseSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    session: DatabaseSession,
) -> User:
    """Resolve the authenticated user from a JWT access token."""

    if credentials is None:
        raise AuthenticationError("Authentication required.")

    try:
        payload = decode_access_token(credentials.credentials)

        if payload.get("type") != "access":
            raise AuthenticationError("Invalid access token.")

        subject = payload.get("sub")

        if not isinstance(subject, str):
            raise AuthenticationError("Invalid access token.")

        user_id = UUID(subject)

    except jwt.InvalidTokenError, ValueError:
        raise AuthenticationError("Invalid or expired access token.") from None

    user = session.get(User, user_id)

    if user is None or not user.is_active:
        raise AuthenticationError("Invalid or inactive account.")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
