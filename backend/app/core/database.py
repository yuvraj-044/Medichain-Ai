from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings

# Import the shared Base from models to ensure all models are registered
from app.models.base import Base

# Import models to register them with Base
from app.models import User, Hospital, Medicine  # noqa: F401


# SQLite's async driver rejects QueuePool sizing arguments.
_pool_kwargs = (
    {}
    if settings.DATABASE_URL.startswith("sqlite")
    else {
        "pool_size": settings.DATABASE_POOL_SIZE,
        "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        "pool_pre_ping": True,
    }
)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    **_pool_kwargs,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    async with async_session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def ensure_schema_columns() -> None:
    """Safely ensure backward-compatible columns exist on SQLite/PostgreSQL dev databases."""
    from sqlalchemy import text

    async with engine.begin() as conn:
        if settings.DATABASE_URL.startswith("sqlite"):
            cols_res = await conn.execute(text("PRAGMA table_info(stock_movements)"))
            existing = {row[1] for row in cols_res.fetchall()}
            if existing:
                if "quantity_before" not in existing:
                    await conn.execute(text("ALTER TABLE stock_movements ADD COLUMN quantity_before INTEGER"))
                if "quantity_after" not in existing:
                    await conn.execute(text("ALTER TABLE stock_movements ADD COLUMN quantity_after INTEGER"))
                if "reason" not in existing:
                    await conn.execute(text("ALTER TABLE stock_movements ADD COLUMN reason VARCHAR(500)"))
        else:
            await conn.execute(text(
                "ALTER TABLE IF EXISTS stock_movements "
                "ADD COLUMN IF NOT EXISTS quantity_before INTEGER, "
                "ADD COLUMN IF NOT EXISTS quantity_after INTEGER, "
                "ADD COLUMN IF NOT EXISTS reason VARCHAR(500)"
            ))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await ensure_schema_columns()


async def close_db() -> None:
    await engine.dispose()