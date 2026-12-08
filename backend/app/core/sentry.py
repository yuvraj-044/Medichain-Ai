"""
Sentry integration for error tracking in MediChain AI.

Provides production-ready error monitoring with:
- Automatic exception capture
- Request context enrichment
- User identification
- Performance monitoring
- Release tracking
"""

import os
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

from app.core.config import settings


def init_sentry() -> None:
    """Initialize Sentry SDK for error tracking."""

    # Only initialize in production/staging with a valid DSN
    sentry_dsn = os.getenv("SENTRY_DSN", getattr(settings, "SENTRY_DSN", ""))

    if not sentry_dsn:
        # Sentry not configured - skip initialization
        return

    if settings.APP_ENV == "development":
        # In development, we can still initialize but with different settings
        # or skip entirely to avoid noise
        pass

    # Configure logging integration to capture logs as breadcrumbs
    sentry_logging = LoggingIntegration(
        level=logging.INFO,  # Capture info and above as breadcrumbs
        event_level=logging.ERROR,  # Send errors as events
    )

    # Initialize Sentry
    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=settings.APP_ENV,
        release=f"medichain-ai@{settings.VERSION}",
        # Integrations
        integrations=[
            FastApiIntegration(
                transaction_style="endpoint",
                failed_request_status_codes={500, 501, 502, 503, 504},
            ),
            SqlalchemyIntegration(),
            RedisIntegration(),
            sentry_logging,
        ],
        # Performance monitoring
        traces_sample_rate=0.1,  # Capture 10% of transactions
        profiles_sample_rate=0.1,  # Profile 10% of transactions
        # Error filtering
        before_send=before_send_filter,
        before_send_transaction=before_send_transaction_filter,
        # Attach stack traces (but not in production response)
        attach_stacktrace=True,
        # Send default PII (user info) - configurable
        send_default_pii=False,
        # Maximum breadcrumbs
        max_breadcrumbs=50,
        # Debug mode
        debug=settings.DEBUG,
    )


def before_send_filter(event: dict, hint: dict) -> dict | None:
    """Filter/modify events before sending to Sentry."""

    # Don't send events for certain exceptions
    if "exception" in event:
        for exc in event["exception"]["values"]:
            exc_type = exc.get("type", "")
            # Filter out common non-actionable errors
            if exc_type in ["asyncio.CancelledError", "GeneratorExit"]:
                return None

    # Add custom tags
    event.setdefault("tags", {})
    event["tags"]["service"] = "medichain-backend"
    event["tags"]["version"] = settings.VERSION

    return event


def before_send_transaction_filter(event: dict, hint: dict) -> dict | None:
    """Filter transactions before sending to Sentry."""

    # Drop health check transactions to reduce noise
    transaction = event.get("transaction", "")
    if transaction in ["/health", "/health/live", "/health/ready", "/health/detailed"]:
        return None

    return event


# Import logging at module level for before_send_filter
import logging


def capture_exception(exc: Exception, context: dict | None = None) -> str | None:
    """Capture an exception with optional context.

    Returns:
        Event ID if captured, None if not.
    """
    with sentry_sdk.push_scope() as scope:
        if context:
            for key, value in context.items():
                scope.set_extra(key, value)
        return sentry_sdk.capture_exception(exc)


def capture_message(message: str, level: str = "info", context: dict | None = None) -> str | None:
    """Capture a message with optional context.

    Args:
        message: The message to capture
        level: Log level (debug, info, warning, error, fatal)
        context: Optional context data

    Returns:
        Event ID if captured, None if not.
    """
    with sentry_sdk.push_scope() as scope:
        if context:
            for key, value in context.items():
                scope.set_extra(key, value)
        return sentry_sdk.capture_message(message, level=level)


def set_user_context(user_id: str, email: str | None = None, role: str | None = None) -> None:
    """Set user context for error tracking."""
    sentry_sdk.set_user({
        "id": user_id,
        "email": email,
        "role": role,
    })


def set_request_context(request) -> None:
    """Set request context for error tracking."""
    with sentry_sdk.configure_scope() as scope:
        scope.set_context("request", {
            "method": request.method,
            "url": str(request.url),
            "headers": dict(request.headers),
            "query_params": dict(request.query_params),
        })


def add_breadcrumb(category: str, message: str, level: str = "info", data: dict | None = None) -> None:
    """Add a breadcrumb for debugging."""
    sentry_sdk.add_breadcrumb(
        category=category,
        message=message,
        level=level,
        data=data or {},
    )


# Context manager for transaction tracking
class SentryTransaction:
    """Context manager for custom transaction tracking."""

    def __init__(self, name: str, op: str = "task"):
        self.name = name
        self.op = op
        self.transaction = None

    def __enter__(self):
        self.transaction = sentry_sdk.start_transaction(
            name=self.name,
            op=self.op,
        )
        return self.transaction

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.transaction:
            if exc_type:
                self.transaction.set_status("internal_error")
            else:
                self.transaction.set_status("ok")
            self.transaction.finish()