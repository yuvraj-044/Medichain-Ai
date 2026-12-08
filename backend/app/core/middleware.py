import time
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.logging import get_logger, set_correlation_id, get_correlation_id


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging requests with correlation IDs."""

    def __init__(self, app):
        super().__init__(app)
        self.logger = get_logger("middleware.request")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get or generate correlation ID
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

        # Set correlation ID in context for this request
        set_correlation_id(correlation_id)

        # Add to request state for access in route handlers
        request.state.correlation_id = correlation_id

        start_time = time.perf_counter()

        # Log request start
        self.logger.info(
            "Request started",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "client_host": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
            }
        )

        try:
            response = await call_next(request)
            process_time = time.perf_counter() - start_time

            # Add correlation ID and timing to response headers
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Process-Time"] = f"{process_time:.4f}"

            # Log request completion
            self.logger.info(
                "Request completed",
                extra={
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "process_time_ms": round(process_time * 1000, 2),
                }
            )
            return response
        except Exception as e:
            process_time = time.perf_counter() - start_time

            # Log request failure
            self.logger.error(
                "Request failed",
                extra={
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "process_time_ms": round(process_time * 1000, 2),
                }
            )
            raise


def setup_cors(app) -> None:
    """Legacy CORS setup - kept for backward compatibility.
    CORS is now configured in main.py with environment-specific settings.
    """
    pass