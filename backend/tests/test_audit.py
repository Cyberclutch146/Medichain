"""The access log's hash chain must not fork when requests for one patient append at the same time."""

import asyncio
import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import User
from app.db.session import Base
from app.modules import audit

pytestmark = pytest.mark.anyio


async def test_concurrent_appends_keep_one_chain(tmp_path):
    # A file database, so each session has its own connection, as under a real server.
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'chain.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    patient = uuid.uuid4()
    async with Session() as db:
        db.add(User(id=patient, role="patient"))
        await db.commit()

    async def read_something():
        async with Session() as db:
            await audit.record(db, actor_id=patient, patient_id=patient, action="view")
            await asyncio.sleep(0.02)  # a request still doing work after logging, before it commits
            await db.commit()

    await asyncio.gather(*(read_something() for _ in range(6)))
    async with Session() as db:
        events = await audit.events_for_patient(db, patient)
    await engine.dispose()
    assert len(events) == 6
    assert audit.chain_is_intact(events)
