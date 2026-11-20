import asyncio
from logging.config import fileConfig

from alembic import context

from app.db import models  # noqa: F401  (registers every table on Base.metadata)
from app.db.session import Base, engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)


def run(connection) -> None:
    # Batch mode lets ALTER TABLE work on SQLite (dev); Postgres ignores it.
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    async with engine.connect() as conn:
        await conn.run_sync(run)


asyncio.run(main())
