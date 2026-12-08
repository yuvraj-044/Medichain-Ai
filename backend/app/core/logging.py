"""
Structured logging configuration for MediChain AI.

Provides JSON-formatted logs with correlation IDs for request tracing.
"""

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.config import settings


# Context variable to store correlation ID across async calls
correlation_id_var: ContextVar[Optional[str]] = ContextVar("correlation_id", default=None)


def get_correlation_id() -> str:
    """Get or generate a correlation ID for the current request context."""
    cid = correlation_id_var.get()
    if cid is None:
        cid = str(uuid.uuid4())
        correlation_id_var.set(cid)
    return cid


def set_correlation_id(cid: str) -> None:
    """Set the correlation ID for the current request context."""
    correlation_id_var.set(cid)


class JSONFormatter(logging.Formatter):
    """JSON log formatter with correlation ID support."""

    def __init__(self, include_correlation_id: bool = True):
        super().__init__()
        self.include_correlation_id = include_correlation_id

    def format(self, record: logging.LogRecord) -> str:
        # Base log data
        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add correlation ID if available
        if self.include_correlation_id:
            cid = correlation_id_var.get()
            if cid:
                log_data["correlation_id"] = cid

        # Add extra fields from record
        extra_fields = {
            k: v for k, v in record.__dict__.items()
            if k not in {
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "lineno", "funcName", "created",
                "msecs", "relativeCreated", "thread", "threadName",
                "processName", "process", "message", "exc_info", "exc_text",
                "stack_info", "getMessage"
            }
        }
        if extra_fields:
            log_data["extra"] = extra_fields

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data, default=str)


class HumanReadableFormatter(logging.Formatter):
    """Human-readable formatter for development."""

    def __init__(self):
        super().__init__(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def format(self, record: logging.LogRecord) -> str:
        # Add correlation ID to message if available
        cid = correlation_id_var.get()
        if cid:
            record.msg = f"[{cid[:8]}] {record.msg}"
        return super().format(record)


def setup_logging() -> None:
    """Configure application logging based on environment."""

    # Clear existing handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()

    # Determine log level
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    root_logger.setLevel(log_level)

    # Create handler
    handler = logging.StreamHandler(sys.stdout)

    # Choose formatter based on environment
    if settings.APP_ENV == "production":
        # Production: JSON structured logs
        formatter = JSONFormatter(include_correlation_id=True)
    else:
        # Development: Human-readable logs
        formatter = HumanReadableFormatter()

    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

    # Set specific logger levels
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    # Ensure our app loggers use the configured level
    logging.getLogger("app").setLevel(log_level)


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the app namespace."""
    return logging.getLogger(f"app.{name}")


# Convenience functions for structured logging
def log_info(logger: logging.Logger, message: str, **kwargs: Any) -> None:
    """Log info with structured extra fields."""
    logger.info(message, extra=kwargs)


def log_warning(logger: logging.Logger, message: str, **kwargs: Any) -> None:
    """Log warning with structured extra fields."""
    logger.warning(message, extra=kwargs)


def log_error(logger: logging.Logger, message: str, **kwargs: Any) -> None:
    """Log error with structured extra fields."""
    logger.error(message, extra=kwargs)


def log_exception(logger: logging.Logger, message: str, **kwargs: Any) -> None:
    """Log exception with structured extra fields."""
    logger.exception(message, extra=kwargs)


# Context manager for correlation ID
class CorrelationContext:
    """Context manager for setting correlation ID."""

    def __init__(self, correlation_id: Optional[str] = None):
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self.previous_id: Optional[str] = None

    def __enter__(self) -> str:
        self.previous_id = correlation_id_var.get()
        correlation_id_var.set(self.correlation_id)
        return self.correlation_id

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.previous_id is not None:
            correlation_id_var.set(self.previous_id)
        else:
            correlation_id_var.set(None)