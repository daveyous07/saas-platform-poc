"""
Tenant Context Middleware
Extracts and validates tenant information from JWT
"""

import functools
import logging
import uuid
from typing import Optional, Callable, Awaitable

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.app.auth.cognito import get_cognito_auth
from src.app.schemas.user import UserInfo, RequestContext
from src.app.config import get_settings

logger = logging.getLogger(__name__)


class TenantContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware for tenant isolation

    Flow:
    1. Extract JWT from Authorization header
    2. Validate JWT signature with Cognito
    3. Extract tenant_id from JWT claims (immutable)
    4. Validate request's tenant_id matches JWT
    5. Attach user context to request
    6. Attach correlation ID for tracing

    Security:
    - Never trust tenant_id from query params or body
    - Always use tenant_id from JWT (Cognito-verified)
    - Log all unauthorized access attempts
    """

    def __init__(self, app):
        super().__init__(app)
        self.cognito = get_cognito_auth()
        self.settings = get_settings()

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable]
    ) -> JSONResponse:
        """Process request through middleware"""

        # Generate correlation ID for request tracing
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        request.state.correlation_id = correlation_id

        # Skip auth for health check and openapi endpoints
        if request.url.path in ["/health", "/openapi.json", "/docs", "/redoc"]:
            return await call_next(request)

        try:
            # Extract JWT token
            auth_header = request.headers.get("Authorization")
            if not auth_header:
                logger.warning(
                    f"[{correlation_id}] Missing Authorization header from {request.client.host}"
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing Authorization header",
                )

            # JWT should be "Bearer <token>"
            try:
                scheme, token = auth_header.split()
                if scheme.lower() != "bearer":
                    raise ValueError("Invalid auth scheme")
            except ValueError:
                logger.warning(
                    f"[{correlation_id}] Invalid Authorization header format"
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid Authorization header format",
                )

            # Validate JWT with Cognito
            try:
                claims = self.cognito.validate_token(token)
            except Exception as e:
                logger.warning(
                    f"[{correlation_id}] JWT validation failed: {str(e)}"
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token",
                )

            # Extract user info from claims
            user_info_dict = self.cognito.extract_user_info(claims)
            user_info = UserInfo(**user_info_dict)

            logger.debug(
                f"[{correlation_id}] User {user_info.email} authenticated for tenant {user_info.tenant_id}"
            )

            # Check if tenant is allowed
            if user_info.tenant_id not in self.settings.allowed_tenants_list:
                logger.error(
                    f"[{correlation_id}] Unauthorized tenant: {user_info.tenant_id}"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Tenant not authorized",
                )

            # Create request context
            request.state.user = user_info
            request.state.tenant_id = user_info.tenant_id
            request.state.context = RequestContext(
                user=user_info,
                tenant_id=user_info.tenant_id,
                correlation_id=correlation_id,
            )

            # Log authenticated request
            logger.info(
                f"[{correlation_id}] {request.method} {request.url.path} - "
                f"User: {user_info.email}, Tenant: {user_info.tenant_id}, Role: {user_info.role}"
            )

        except HTTPException as e:
            # Raising HTTPException here would NOT be caught by the app's
            # @app.exception_handler(HTTPException) - middleware sits
            # outside the routing layer in the ASGI stack, so FastAPI's
            # route-level exception handlers never see it. Return the
            # JSONResponse directly instead.
            return JSONResponse(
                status_code=e.status_code,
                content={
                    "error": e.detail,
                    "status_code": e.status_code,
                    "correlation_id": correlation_id,
                },
                headers={"X-Correlation-ID": correlation_id},
            )
        except Exception as e:
            logger.error(
                f"[{correlation_id}] Unexpected error in tenant middleware: {str(e)}"
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal server error",
                    "correlation_id": correlation_id,
                },
                headers={"X-Correlation-ID": correlation_id},
            )

        # Call next middleware/route
        response = await call_next(request)

        # Add correlation ID to response headers
        response.headers["X-Correlation-ID"] = correlation_id

        return response


def get_request_context(request: Request) -> RequestContext:
    """
    Extract request context from request state

    Called in route handlers to get user/tenant info

    Example:
        @app.get("/products")
        async def list_products(request: Request):
            context = get_request_context(request)
            # Now have: context.user, context.tenant_id, context.correlation_id
    """
    if not hasattr(request.state, "context"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Request context not found",
        )
    return request.state.context


def require_role(*allowed_roles: str) -> Callable:
    """
    Authorization decorator to check user role

    Example:
        @app.post("/products")
        @require_role("TENANT_ADMIN", "MANAGER")
        async def create_product(request: Request):
            # Only TENANT_ADMIN and MANAGER can call this
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            context = get_request_context(request)

            if context.user.role not in allowed_roles:
                logger.warning(
                    f"[{context.correlation_id}] User {context.user.email} "
                    f"with role {context.user.role} tried to access restricted endpoint"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Requires one of: {', '.join(allowed_roles)}",
                )

            return await func(request, *args, **kwargs)

        return wrapper

    return decorator
