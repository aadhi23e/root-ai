import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base exception for expected application errors."""

    def __init__(
        self,
        message: str,
        status_code: int,
        error_code: str,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class ConflictError(AppException):
    """Resource conflict."""

    def __init__(self, message: str, error_code: str = "resource_conflict") -> None:
        super().__init__(message, 409, error_code)


class NotFoundError(AppException):
    """Requested resource does not exist or is not accessible."""

    def __init__(
        self,
        message: str = "Resource not found.",
        error_code: str = "resource_not_found",
    ) -> None:
        super().__init__(message, 404, error_code)


class AuthenticationError(AppException):
    """Authentication failure."""

    def __init__(
        self,
        message: str = "Invalid email or password.",
        error_code: str = "authentication_failed",
    ) -> None:
        super().__init__(message, 401, error_code)


class AuthorizationError(AppException):
    """Authorization failure."""

    def __init__(
        self,
        message: str = "You are not authorized to access this resource.",
        error_code: str = "forbidden",
    ) -> None:
        super().__init__(message, 403, error_code)


def _error_response(
    request: Request,
    status_code: int,
    error_code: str,
    message: str,
    details: Any = None,
) -> JSONResponse:
    """Build a consistent API error response."""

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized API exception handlers."""

    @app.exception_handler(AppException)
    async def handle_app_exception(
        request: Request,
        exc: AppException,
    ) -> JSONResponse:
        return _error_response(
            request,
            exc.status_code,
            exc.error_code,
            exc.message,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(part) for part in error["loc"]),
                "message": error["msg"],
            }
            for error in exc.errors()
        ]

        return _error_response(
            request,
            422,
            "validation_error",
            "The request contains invalid data.",
            errors,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        messages: Mapping[int, tuple[str, str]] = {
            401: ("authentication_failed", "Authentication required."),
            403: ("forbidden", "Access is forbidden."),
            404: ("not_found", "Resource not found."),
        }

        code, message = messages.get(
            exc.status_code,
            ("http_error", str(exc.detail)),
        )

        return _error_response(
            request,
            exc.status_code,
            code,
            message,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)

        logger.exception(
            "Unhandled application exception",
            extra={"request_id": request_id},
        )

        return _error_response(
            request,
            500,
            "internal_server_error",
            "An unexpected error occurred.",
        )
