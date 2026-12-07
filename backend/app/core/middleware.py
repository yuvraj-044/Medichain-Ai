import time
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from app.core.config import settings


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start_time = time.time()

        # Add request ID to request state
        request.state.request_id = request_id

        # Log request
        print(f"[{request_id}] {request.method} {request.url.path} - Started")

        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            print(f"[{request_id}] {request.method} {request.url.path} - Completed in {process_time:.3f}s - Status: {response.status_code}")
            return response
        except Exception as e:
            process_time = time.time() - start_time
            print(f"[{request_id}] {request.method} {request.url.path} - Failed in {process_time:.3f}s - Error: {str(e)}")
            raise


def setup_cors(app) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
    )