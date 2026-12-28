from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from scope_backend.config import get_settings

_engine_cache: dict[str, AsyncEngine] = {}


@lru_cache(maxsize=4)
def _session_factory(database_url: str) -> async_sessionmaker[AsyncSession]:
    settings = get_settings()
    if database_url.startswith("postgresql+asyncpg://"):
        engine = create_async_engine(
            database_url,
            pool_pre_ping=True,
            pool_use_lifo=True,
            pool_recycle=settings.database_pool_recycle_seconds,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            pool_timeout=settings.database_pool_timeout_seconds,
        )
    else:
        engine = create_async_engine(
            database_url,
            pool_pre_ping=True,
            pool_use_lifo=True,
            pool_recycle=settings.database_pool_recycle_seconds,
        )
    _engine_cache[database_url] = engine
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    factory = _session_factory(get_settings().database_url)
    async with factory() as session:
        yield session


async def dispose_database_engines() -> None:
    engines = tuple(_engine_cache.values())
    _engine_cache.clear()
    _session_factory.cache_clear()
    for engine in engines:
        await engine.dispose()
