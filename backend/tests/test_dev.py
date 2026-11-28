"""Local demo: dev sign-in (off by default, SQLite only), the in-memory chain, and the seed script."""

import importlib.util
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app import dev
from app.core import chain as chainlib
from app.core.config import get_settings
from app.db.models import ChainRegistration
from app.db.session import Base, SessionLocal, engine
from app.main import create_app

from .conftest import auth

pytestmark = pytest.mark.anyio

SEED = Path(__file__).resolve().parents[1] / "scripts" / "seed_demo.py"


def load_seed():
    spec = importlib.util.spec_from_file_location("seed_demo", SEED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def settings(monkeypatch):
    """Set env vars for one test; the settings cache is cleared before and after."""

    def apply(**env):
        for k, v in env.items():
            monkeypatch.setenv(k, v)
        get_settings.cache_clear()
        chainlib.get_chain.cache_clear()

    yield apply
    monkeypatch.undo()
    get_settings.cache_clear()
    chainlib.get_chain.cache_clear()


@pytest.fixture
async def dev_client(settings):
    settings(DEV_LOGIN="true", CHAIN_RPC_URL="memory")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as c:
        yield c


async def dev_token(client, who):
    r = await client.post("/api/v1/dev/token", json={"as": who})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


async def test_dev_sign_in_is_off_unless_enabled(client):
    assert (await client.post("/api/v1/dev/token", json={"as": "patient"})).status_code == 404


async def test_dev_tokens_sign_in_the_demo_patient_and_doctor(dev_client):
    me = (await dev_client.post("/api/v1/auth/session/exchange", headers=auth(await dev_token(dev_client, "patient")))).json()
    assert me["role"] == "patient" and me["id"] == str(dev.DEMO["patient"].id)
    doc = (await dev_client.post("/api/v1/auth/session/exchange", headers=auth(await dev_token(dev_client, "doctor")))).json()
    assert doc["role"] == "doctor" and doc["id"] == str(dev.DEMO["doctor"].id)
    assert (await dev_client.post("/api/v1/dev/token", json={"as": "admin"})).status_code == 422


def test_dev_sign_in_refuses_anything_but_sqlite(settings):
    settings(DEV_LOGIN="true", DATABASE_URL="postgresql+asyncpg://u:p@db.example.com/postgres")
    with pytest.raises(RuntimeError, match="DEV_LOGIN"):
        create_app()


def test_memory_chain_registers_and_verifies(settings):
    settings(CHAIN_RPC_URL="memory")
    chain = chainlib.get_chain()
    assert chain is not None and chain.network == "local-evm"
    c = chainlib.commitment("ab" * 32, b"\x02" * 32)
    chain.register(c)
    assert chain.verify(c)[0] is True


async def test_seed_builds_the_walkthrough_once_and_survives_a_chain_restart(dev_client):
    seed = load_seed()
    report = await seed.seed(dev_client)
    assert report["created"] is True
    assert (await seed.seed(dev_client))["created"] is False  # idempotent

    patient = auth(await dev_token(dev_client, "patient"))
    docs = (await dev_client.get("/api/v1/documents", headers=patient)).json()
    assert len(docs) == 4
    by_status = sorted(d["status"] for d in docs)
    assert by_status == ["registered", "registered", "registered", "uploaded"]
    pending = next(d for d in docs if d["status"] == "uploaded")
    values = (await dev_client.get(f"/api/v1/documents/{pending['id']}/extraction", headers=patient)).json()["observations"]
    assert any(o["needs_review"] for o in values)  # one misread left for the review step

    doctor = auth(await dev_token(dev_client, "doctor"))
    summary = (await dev_client.get(f"/api/v1/doctor/patients/{dev.DEMO['patient'].id}/summary", headers=doctor)).json()
    assert summary["full_name"] == dev.DEMO["patient"].name and summary["tests"]

    # A restarted server has a fresh in-memory chain; replay puts registered reports back on it.
    chainlib.get_chain.cache_clear()
    registered = next(d for d in docs if d["status"] == "registered")
    before = (await dev_client.get(f"/api/v1/documents/{registered['id']}/verification", headers=patient)).json()
    assert before["on_chain"]["registered"] is False
    # A record from a shared network must never be rewritten with local data.
    elsewhere = [d for d in docs if d["status"] == "registered"][1]["id"]
    async with SessionLocal() as db:
        row = await db.scalar(select(ChainRegistration).where(ChainRegistration.document_id == uuid.UUID(elsewhere)))
        row.network, row.tx_hash = "polygon-amoy", "0x" + "ab" * 32
        await db.commit()

    assert await dev.restore_local_chain(chainlib.get_chain()) == 2
    after = (await dev_client.get(f"/api/v1/documents/{registered['id']}/verification", headers=patient)).json()
    assert after["on_chain"]["registered"] is True and after["registration"]["tx_hash"]
    kept = (await dev_client.get(f"/api/v1/documents/{elsewhere}/verification", headers=patient)).json()["registration"]
    assert kept["network"] == "polygon-amoy" and kept["tx_hash"] == "0x" + "ab" * 32
