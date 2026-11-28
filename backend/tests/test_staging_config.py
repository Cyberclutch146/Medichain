"""Staging configuration pre-flight and health route tests (C5)."""

import base64
import os

import pytest

from app.core.config import Settings
from scripts.verify_staging import validate_staging_settings

pytestmark = pytest.mark.anyio


async def test_health_endpoint_returns_ok(client):
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_staging_preflight_catches_unsafe_defaults_and_accepts_valid_config():
    unsafe = Settings(_env_file=None, dev_login=True, database_url="sqlite+aiosqlite:///./dev.db", chain_rpc_url="memory", master_kek="")
    errors = validate_staging_settings(unsafe)
    assert any("DEV_LOGIN" in e for e in errors)
    assert any("Postgres" in e for e in errors)
    assert any("MASTER_KEK" in e for e in errors)

    valid_kek = base64.b64encode(os.urandom(32)).decode()
    safe = Settings(
        _env_file=None,
        dev_login=False,
        database_url="postgresql+asyncpg://postgres:pw@db.example.supabase.co:5432/postgres",
        supabase_url="https://example.supabase.co",
        supabase_service_key="sb-service-key",
        master_kek=valid_kek,
        chain_rpc_url="https://rpc-amoy.polygon.technology",
        relayer_private_key="0x" + "1" * 64,
        registry_address="0x" + "2" * 40,
    )
    assert validate_staging_settings(safe) == []
