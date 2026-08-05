"""
FastAPI Application Entry Point
Initializes app, middleware, and routes
"""

import logging
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from src.app.config import get_settings
from src.app.middleware.tenant import TenantContextMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application

    Initialization order:
    1. Create FastAPI instance
    2. Load settings
    3. Add middleware (CORS, tenant context)
    4. Add exception handlers
    5. Include routes
    6. Add startup/shutdown events
    """

    settings = get_settings()

    # Create app
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Multi-tenant SaaS e-commerce platform",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
    )

    # ========================================================================
    # CORS Middleware
    # ========================================================================
    # Allows frontend on localhost to call backend
    # In production: configure with actual domain

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", "Authorization"],
    )

    # ========================================================================
    # Tenant Context Middleware
    # ========================================================================
    # Must be added AFTER CORS so it runs on all requests
    # Validates JWT and attaches user context

    app.add_middleware(TenantContextMiddleware)

    # ========================================================================
    # Exception Handlers
    # ========================================================================

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions with correlation ID"""
        correlation_id = getattr(request.state, "correlation_id", "unknown")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "status_code": exc.status_code,
                "correlation_id": correlation_id,
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions"""
        correlation_id = getattr(request.state, "correlation_id", "unknown")
        logger.error(f"[{correlation_id}] Unexpected error: {str(exc)}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "correlation_id": correlation_id,
            },
        )

    # ========================================================================
    # Health Check Endpoint
    # ========================================================================
    # No auth required - for load balancers and monitoring

    @app.get("/health", tags=["health"])
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "UP",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        }

    # ========================================================================
    # Ready Check Endpoint
    # ========================================================================
    # Health check that verifies dependencies

    @app.get("/ready", tags=["health"])
    async def readiness_check():
        """Readiness check - verifies dependencies"""
        checks = {
            "cognito": "✓" if settings.cognito_user_pool_id else "✗",
            "dynamodb": "✓" if settings.dynamodb_products_table else "✗",
            "s3": "✓" if settings.s3_bucket else "✗",
            "rds": "✓" if settings.rds_host else "✗",
        }

        all_ready = all(v == "✓" for v in checks.values())

        return {
            "ready": all_ready,
            "checks": checks,
            "environment": settings.environment,
        }

    # ========================================================================
    # Startup Event
    # ========================================================================

    @app.on_event("startup")
    async def startup_event():
        """Application startup"""
        logger.info(f"Starting {settings.app_name} v{settings.app_version}")
        logger.info(f"Environment: {settings.environment}")
        logger.info(f"Region: {settings.aws_region}")
        logger.info(f"Cognito User Pool: {settings.cognito_user_pool_id}")

    @app.on_event("shutdown")
    async def shutdown_event():
        """Application shutdown"""
        logger.info(f"Shutting down {settings.app_name}")

    # ========================================================================
    # Include Routes
    # ========================================================================
    # Import and register route modules

    from src.app.api.routes import products_router

    app.include_router(products_router)

    @app.get("/", tags=["info"])
    async def root():
        """Root endpoint"""
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "docs": "/docs" if settings.debug else "Not available",
        }

    return app


# Create app instance for Lambda handler
app = create_app()


# ============================================================================
# Lambda Handler for AWS Lambda + API Gateway
# ============================================================================
# When deployed to Lambda, this is the entry point

from mangum import Mangum

lambda_handler = Mangum(app)


if __name__ == "__main__":
    import uvicorn

    app_instance = create_app()
    uvicorn.run(
        app_instance,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=True,
    )
