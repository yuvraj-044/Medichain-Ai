from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db, async_session_maker
from app.core.exceptions import (
    AppException,
    ValidationException,
    NotFoundException,
    ConflictException,
    AuthorizationException,
)
from app.core.health import run_health_checks, HealthStatus
from app.core.logging import setup_logging
from app.core.middleware import RequestLoggingMiddleware
from app.core.sentry import init_sentry
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup - Configure structured logging
    setup_logging()

    # Initialize Sentry for error tracking
    init_sentry()

    # Initialize database
    await init_db()

    # Log startup
    import logging
    logger = logging.getLogger("app.main")
    logger.info(
        "Application starting",
        extra={
            "version": settings.VERSION,
            "environment": settings.APP_ENV,
        }
    )

    yield

    # Shutdown
    logger.info("Application shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="MediChain AI - Healthcare Medicine Supply Intelligence Platform",
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.APP_ENV != "production" else None,
        docs_url=f"{settings.API_V1_STR}/docs" if settings.APP_ENV != "production" else None,
        redoc_url=f"{settings.API_V1_STR}/redoc" if settings.APP_ENV != "production" else None,
        lifespan=lifespan,
    )

    # CORS - Restrictive in production
    if settings.APP_ENV == "production":
        # Production: Restrict to only necessary methods and headers
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "Accept",
                "Origin",
                "X-Requested-With",
            ],
            expose_headers=["X-Total-Count", "X-Page-Count"],
            max_age=600,  # Cache preflight for 10 minutes
        )
    else:
        # Development: More permissive for easier testing
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Custom middleware
    app.add_middleware(RequestLoggingMiddleware)

    # Exception handlers
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        detail = getattr(exc, "detail", None) or getattr(exc, "message", str(exc))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": exc.error_code},
        )

    @app.exception_handler(ValidationException)
    async def validation_exception_handler(request: Request, exc: ValidationException):
        detail = getattr(exc, "detail", None) or getattr(exc, "message", str(exc))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": exc.error_code, "errors": getattr(exc, "errors", {})},
        )

    @app.exception_handler(NotFoundException)
    async def not_found_exception_handler(request: Request, exc: NotFoundException):
        detail = getattr(exc, "detail", None) or getattr(exc, "message", str(exc))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": exc.error_code},
        )

    @app.exception_handler(ConflictException)
    async def conflict_exception_handler(request: Request, exc: ConflictException):
        detail = getattr(exc, "detail", None) or getattr(exc, "message", str(exc))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": exc.error_code},
        )

    @app.exception_handler(AuthorizationException)
    async def authorization_exception_handler(request: Request, exc: AuthorizationException):
        detail = getattr(exc, "detail", None) or getattr(exc, "message", str(exc))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": exc.error_code},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        # Log the exception with structured logging
        import logging
        from app.core.logging import get_correlation_id

        logger = logging.getLogger("app.main")
        logger.exception(
            "Unhandled exception occurred",
            extra={
                "path": request.url.path,
                "method": request.method,
                "correlation_id": get_correlation_id(),
            }
        )

        return JSONResponse(
            status_code=503,
            content={"detail": "Internal server error", "error_code": "INTERNAL_SERVER_ERROR"},
        )

    # Health check endpoints
    @app.get("/health", tags=["Health"])
    async def health_check(response: Response):
        """Basic health check - returns minimal info for load balancers."""
        health = await run_health_checks(include_redis=False, include_disk=False)
        # Set HTTP status based on health
        if health.status == HealthStatus.UNHEALTHY:
            response.status_code = 503
        elif health.status == HealthStatus.DEGRADED:
            response.status_code = 200  # Still OK but with warnings
        return health.to_dict()

    @app.get("/health/detailed", tags=["Health"])
    async def detailed_health_check(response: Response):
        """Detailed health check with all components."""
        health = await run_health_checks()
        if health.status == HealthStatus.UNHEALTHY:
            response.status_code = 503
        elif health.status == HealthStatus.DEGRADED:
            response.status_code = 200
        return health.to_dict()

    @app.get("/health/live", tags=["Health"])
    async def liveness_check():
        """Kubernetes liveness probe - just checks if app is running."""
        return {"status": "alive", "version": settings.VERSION}

    @app.get("/health/ready", tags=["Health"])
    async def readiness_check(response: Response):
        """Kubernetes readiness probe - checks if app can serve traffic."""
        health = await run_health_checks(include_redis=True, include_disk=True)
        if health.status == HealthStatus.UNHEALTHY:
            response.status_code = 503
        return health.to_dict()

    # API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)

    return app


app = create_app()