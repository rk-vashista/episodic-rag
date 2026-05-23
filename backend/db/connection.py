from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from backend.config import get_settings

from urllib.parse import urlparse, urlencode, parse_qs, urlunparse

settings = get_settings()

# NeonDB uses postgres:// — SQLAlchemy async needs postgresql+asyncpg://
_db_url = settings.database_url.strip()
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

# Strip query params asyncpg doesn't understand (sslmode, channel_binding)
# SSL is handled via connect_args={"ssl": "require"} instead
_parsed = urlparse(_db_url)
_qs = parse_qs(_parsed.query)
_qs.pop("sslmode", None)
_qs.pop("channel_binding", None)
_clean_query = urlencode({k: v[0] for k, v in _qs.items()})
_db_url = urlunparse(_parsed._replace(query=_clean_query))

engine = create_async_engine(
    _db_url,
    echo=False,
    pool_size=5,
    max_overflow=10,
    connect_args={"ssl": "require"},
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


async def get_db():
    """FastAPI dependency — yields an async DB session."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """Create all tables and enable pgvector extension on NeonDB."""
    from backend.db import models  # noqa: F401 — registers all ORM models

    async with engine.begin() as conn:
        await conn.execute(
            __import__("sqlalchemy").text("CREATE EXTENSION IF NOT EXISTS vector")
        )
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database initialised successfully.")
