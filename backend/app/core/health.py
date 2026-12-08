"""
Health check utilities for MediChain AI.

Provides comprehensive health checks for:
- Database connectivity
- Redis connectivity
- Disk space
- Application status
"""

import os
import shutil
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import engine


class HealthStatus(str, Enum):
    """Health check status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class HealthCheckResult:
    """Result of a single health check."""
    name: str
    status: HealthStatus
    message: str
    latency_ms: Optional[float] = None
    details: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
        }
        if self.latency_ms is not None:
            result["latency_ms"] = round(self.latency_ms, 2)
        if self.details:
            result["details"] = self.details
        return result


@dataclass
class HealthCheckResponse:
    """Overall health check response."""
    status: HealthStatus
    version: str
    environment: str
    timestamp: str
    checks: List[HealthCheckResult]

    @property
    def is_healthy(self) -> bool:
        return self.status == HealthStatus.HEALTHY

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "version": self.version,
            "environment": self.environment,
            "timestamp": self.timestamp,
            "checks": [check.to_dict() for check in self.checks],
        }


async def check_database(db: Optional[AsyncSession] = None) -> HealthCheckResult:
    """Check database connectivity and responsiveness."""
    start_time = time.perf_counter()
    session = db
    should_close = False

    try:
        if session is None:
            # Create a new session if not provided
            from app.core.database import async_session_maker
            session = async_session_maker()
            should_close = True

        # Simple query to verify connection
        await session.execute(text("SELECT 1"))
        await session.commit()

        latency_ms = (time.perf_counter() - start_time) * 1000

        # Check if we can also query a table
        result = await session.execute(text("SELECT COUNT(*) FROM hospitals"))
        count = result.scalar()

        return HealthCheckResult(
            name="database",
            status=HealthStatus.HEALTHY,
            message=f"Database connection successful. {count} hospitals registered.",
            latency_ms=latency_ms,
            details={"hospital_count": count, "driver": "asyncpg" if "postgresql" in settings.DATABASE_URL else "sqlite"},
        )
    except Exception as e:
        latency_ms = (time.perf_counter() - start_time) * 1000
        return HealthCheckResult(
            name="database",
            status=HealthStatus.UNHEALTHY,
            message=f"Database connection failed: {str(e)}",
            latency_ms=latency_ms,
            details={"error": str(e)},
        )
    finally:
        if should_close and session:
            await session.close()


async def check_redis() -> HealthCheckResult:
    """Check Redis connectivity and responsiveness."""
    start_time = time.perf_counter()

    try:
        # Parse Redis URL to get connection details
        redis_url = settings.REDIS_URL
        client = redis.from_url(redis_url, encoding="utf-8", decode_responses=True)

        # Ping Redis
        await client.ping()

        # Get some info
        info = await client.info("memory")
        used_memory = info.get("used_memory_human", "unknown")

        await client.close()

        latency_ms = (time.perf_counter() - start_time) * 1000

        return HealthCheckResult(
            name="redis",
            status=HealthStatus.HEALTHY,
            message=f"Redis connection successful. Memory used: {used_memory}",
            latency_ms=latency_ms,
            details={"used_memory": used_memory},
        )
    except Exception as e:
        latency_ms = (time.perf_counter() - start_time) * 1000
        return HealthCheckResult(
            name="redis",
            status=HealthStatus.DEGRADED,  # Redis is optional for core functionality
            message=f"Redis connection failed: {str(e)}",
            latency_ms=latency_ms,
            details={"error": str(e)},
        )


def check_disk_space(path: str = "/") -> HealthCheckResult:
    """Check available disk space."""
    start_time = time.perf_counter()

    try:
        total, used, free = shutil.disk_usage(path)
        free_percent = (free / total) * 100
        free_gb = free / (1024 ** 3)

        # Determine status based on free space
        if free_percent < 5:
            status = HealthStatus.UNHEALTHY
            message = f"Critical: Only {free_percent:.1f}% disk space free ({free_gb:.1f} GB)"
        elif free_percent < 15:
            status = HealthStatus.DEGRADED
            message = f"Warning: Only {free_percent:.1f}% disk space free ({free_gb:.1f} GB)"
        else:
            status = HealthStatus.HEALTHY
            message = f"Disk space OK: {free_percent:.1f}% free ({free_gb:.1f} GB)"

        latency_ms = (time.perf_counter() - start_time) * 1000

        return HealthCheckResult(
            name="disk",
            status=status,
            message=message,
            latency_ms=latency_ms,
            details={
                "total_gb": round(total / (1024 ** 3), 2),
                "used_gb": round(used / (1024 ** 3), 2),
                "free_gb": round(free_gb, 2),
                "free_percent": round(free_percent, 1),
                "path": path,
            },
        )
    except Exception as e:
        latency_ms = (time.perf_counter() - start_time) * 1000
        return HealthCheckResult(
            name="disk",
            status=HealthStatus.DEGRADED,
            message=f"Disk check failed: {str(e)}",
            latency_ms=latency_ms,
            details={"error": str(e)},
        )


def check_application() -> HealthCheckResult:
    """Check basic application status."""
    return HealthCheckResult(
        name="application",
        status=HealthStatus.HEALTHY,
        message="Application is running",
        details={
            "version": settings.VERSION,
            "environment": settings.APP_ENV,
            "debug": settings.DEBUG,
        },
    )


async def run_health_checks(
    db: Optional[AsyncSession] = None,
    include_redis: bool = True,
    include_disk: bool = True,
) -> HealthCheckResponse:
    """
    Run all health checks and return aggregated result.

    Args:
        db: Optional database session to use
        include_redis: Whether to check Redis
        include_disk: Whether to check disk space

    Returns:
        HealthCheckResponse with overall status and individual check results
    """
    from datetime import datetime, timezone

    checks: List[HealthCheckResult] = []

    # Always check application
    checks.append(check_application())

    # Check database
    checks.append(await check_database(db))

    # Check Redis (optional)
    if include_redis:
        checks.append(await check_redis())

    # Check disk space
    if include_disk:
        checks.append(check_disk_space())

    # Determine overall status
    statuses = [check.status for check in checks]
    if HealthStatus.UNHEALTHY in statuses:
        overall_status = HealthStatus.UNHEALTHY
    elif HealthStatus.DEGRADED in statuses:
        overall_status = HealthStatus.DEGRADED
    else:
        overall_status = HealthStatus.HEALTHY

    return HealthCheckResponse(
        status=overall_status,
        version=settings.VERSION,
        environment=settings.APP_ENV,
        timestamp=datetime.now(timezone.utc).isoformat(),
        checks=checks,
    )