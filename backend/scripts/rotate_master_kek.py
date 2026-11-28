"""Replace MASTER_KEK without losing data: re-wrap every patient's key under a new master key.

    NEW_MASTER_KEK=<32 random bytes, base64> uv run python scripts/rotate_master_kek.py

The current key comes from MASTER_KEK (environment or backend/.env) as usual. Stop the API first,
run this once, then put the new key in MASTER_KEK. It is one transaction: a wrong current key
changes nothing. It prints only a count, never a key. If PHONE_OTP_SECRET is unset, phone sign-in
tokens are signed with MASTER_KEK, so rotating it also signs everyone out of phone sessions.
"""

import asyncio
import base64
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core import crypto  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402


async def main() -> None:
    raw = os.environ.get("NEW_MASTER_KEK", "")
    try:
        new = base64.b64decode(raw, validate=True)
    except ValueError:
        new = b""
    if len(new) != 32:
        sys.exit("Set NEW_MASTER_KEK to 32 random bytes, base64-encoded")
    old = crypto.master_kek()
    if new == old:
        sys.exit("NEW_MASTER_KEK is the current MASTER_KEK")
    async with SessionLocal() as db:
        n = await crypto.rewrap_patient_keys(db, old, new)
        await db.commit()
    print(f"Re-wrapped {n} patient keys. Now set MASTER_KEK to the new key.")


if __name__ == "__main__":
    asyncio.run(main())
