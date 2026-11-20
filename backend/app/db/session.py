import logging
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

_url = get_settings().database_url
# No PHI in logs (AGENTS.md §3.2): SQLAlchemy never prints bound values, even in errors, and the
# SQLite driver's DEBUG log (which prints every statement with its values) stays off.
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
# An in-memory SQLite database lives only as long as its single connection (tests).
_extra = {"poolclass": StaticPool} if ":memory:" in _url else {}
engine = create_async_engine(_url, hide_parameters=True, **_extra)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
