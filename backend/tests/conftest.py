import base64
import os
import tempfile
import time
import uuid

import jwt
import pytest

# Test configuration is set before the app is imported; nothing here is a real secret.
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SUPABASE_JWT_SECRET"] = "test-secret-not-real-0123456789abcdef"
os.environ["MASTER_KEK"] = base64.b64encode(b"k" * 32).decode()  # test-only key
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="medichain-test-")

from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.config import Settings  # noqa: E402

Settings.model_config["env_file"] = None  # a developer's backend/.env (e.g. DEV_LOGIN) must not leak into tests

from app.db.session import Base, engine  # noqa: E402
from app.main import create_app  # noqa: E402

SECRET = os.environ["SUPABASE_JWT_SECRET"]


@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_token(sub: str | None = None, *, role: str | None = None, email: str = "asha@example.com", **overrides) -> str:
    """A Supabase-shaped access token signed with the test secret."""
    now = int(time.time())
    claims = {
        "sub": sub or str(uuid.uuid4()),
        "aud": "authenticated",
        "role": "authenticated",
        "email": email,
        "iat": now,
        "exp": now + 3600,
        "app_metadata": {"role": role} if role else {},
        "user_metadata": {},
    }
    claims.update(overrides)
    return jwt.encode(claims, SECRET, algorithm="HS256")


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def client():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as c:
        yield c
