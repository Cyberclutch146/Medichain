from pathlib import Path

from alembic import command
from alembic.config import Config

from app.db.session import Base, engine  # noqa: F401  (same in-memory database as the app)


def test_migrations_build_the_same_schema_as_the_models():
    """`alembic upgrade head` then `alembic check`: fails if a model changed without a migration."""
    import asyncio

    async def reset():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")

    asyncio.run(reset())
    cfg = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(__file__).parents[1] / "alembic"))
    command.upgrade(cfg, "head")
    command.check(cfg)
