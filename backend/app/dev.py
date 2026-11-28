"""Local demo only: sign in as the demo patient or doctor without Supabase, synthetic lab PDFs, and
restoring a local chain (in-memory or Hardhat) that forgot everything. Sign-in is off unless
DEV_LOGIN=true; the local shortcuts are refused on anything but SQLite, so a deployed API can never
mint its own tokens or point its records at a throwaway chain."""

import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import jwt
from eth_account import Account
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.core import chain as chainlib
from app.core import crypto
from app.core.config import Settings, get_settings
from app.db.models import ChainRegistration, DoctorProfile, Document, User
from app.db.session import SessionLocal

MEMORY_CHAIN = "memory"


@dataclass(frozen=True)
class DemoUser:
    id: uuid.UUID
    role: str
    email: str
    name: str


# Fixed ids so the seed script, the frontend and a fresh token all mean the same people. Synthetic.
DEMO = {
    "patient": DemoUser(uuid.UUID("00000000-0000-4000-8000-0000000a5a01"), "patient", "asha.demo@example.com", "Asha Sharma (demo)"),
    "doctor": DemoUser(uuid.UUID("00000000-0000-4000-8000-0000000d0c01"), "doctor", "rao.demo@example.com", "Dr. Meera Rao (demo)"),
}


def check_settings(s: Settings) -> None:
    """Startup guard: the demo shortcuts only run against a local SQLite database."""
    local = s.database_url.startswith("sqlite")
    if s.dev_login and not local:
        raise RuntimeError("DEV_LOGIN is for a local SQLite demo only; unset it for any shared database")
    if s.auto_verify_doctors and not local:
        raise RuntimeError("AUTO_VERIFY_DOCTORS approves every doctor application; it is for a local SQLite demo only")
    if s.dev_login and not s.supabase_jwt_secret:
        raise RuntimeError("DEV_LOGIN needs SUPABASE_JWT_SECRET (any local string) to sign demo tokens")
    if s.chain_rpc_url == MEMORY_CHAIN and not local:
        raise RuntimeError("CHAIN_RPC_URL=memory is for a local SQLite demo only")
    if s.chain_rpc_url and s.chain_id == chainlib.HARDHAT_CHAIN_ID and not local:
        raise RuntimeError("CHAIN_ID=31337 (a local Hardhat node) is for a local SQLite demo only")
    if s.relayer_private_key and s.chain_id != chainlib.HARDHAT_CHAIN_ID:
        try:
            address = Account.from_key(s.relayer_private_key).address
        except Exception:
            raise RuntimeError("RELAYER_PRIVATE_KEY is not a valid private key") from None  # never echo it
        if chainlib.is_hardhat_address(address):
            raise RuntimeError("RELAYER_PRIVATE_KEY is a public Hardhat test key; it is only allowed with CHAIN_ID=31337")


def mint_token(who: str, hours: int = 8) -> str:
    """A Supabase-shaped access token for a demo user, signed with the local secret."""
    s, user, now = get_settings(), DEMO[who], int(time.time())
    claims = {
        "sub": str(user.id),
        "aud": s.jwt_audience,
        "role": "authenticated",
        "email": user.email,
        "iat": now,
        "exp": now + hours * 3600,
        "app_metadata": {"role": user.role},
        "user_metadata": {"full_name": user.name},
    }
    return jwt.encode(claims, s.supabase_jwt_secret, algorithm="HS256")


router = APIRouter(prefix="/dev", tags=["dev"])


class TokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    who: Literal["patient", "doctor"] = Field(alias="as")


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: uuid.UUID
    role: str


@router.post("/token", response_model=TokenOut)
async def dev_token(body: TokenIn) -> TokenOut:
    user = DEMO[body.who]
    if body.who == "doctor":
        async with SessionLocal() as db:
            row = await db.get(User, user.id)
            if row is None:
                row = User(id=user.id, role="doctor", email=user.email, full_name=user.name)
                db.add(row)
                await db.flush()
            if await db.get(DoctorProfile, user.id) is None:
                db.add(
                    DoctorProfile(
                        user_id=user.id,
                        registration_number="DEMO-NMC-0001",
                        council="National Medical Commission (demo)",
                        specialty="Internal Medicine",
                        verification_status="verified",
                        verified_at=datetime.now(UTC),
                        share_code="DR-DEMO01",
                    )
                )
            await db.commit()
    return TokenOut(access_token=mint_token(body.who), user_id=user.id, role=user.role)


async def restore_local_chain(chain: chainlib.Chain) -> int:
    """At startup on a local chain: redeploy the registry if the node forgot it, then put the
    reports registered locally back on it. Returns how many were re-registered."""
    try:
        await run_in_threadpool(chain.ensure_checked)
    except chainlib.ContractMissing:
        await run_in_threadpool(chainlib.redeploy_local, chain)
    return await replay_local_chain(chain)


async def replay_local_chain(chain: chainlib.Chain) -> int:
    """Re-register what the local chain no longer has, so verification still matches the database.
    Records from a shared network are never touched.

    shortcut: one transaction per report, each waiting for a block (2 s on Hardhat) and for the RPC
    budget, during startup, which `med` gives 120 s: enough for about 40 reports [ESTIMATE].
    Phase 5 re-anchors one root per batch instead."""
    if chain.network not in chainlib.LOCAL_NETWORKS:
        return 0
    n = 0
    async with SessionLocal() as db:
        local = select(ChainRegistration, Document).join(Document, Document.id == ChainRegistration.document_id)
        for reg, doc in (await db.execute(local.where(ChainRegistration.network.in_(chainlib.LOCAL_NETWORKS)))).all():
            kek = await crypto.get_patient_kek(db, doc.patient_id)
            c = doc.commitment or chainlib.commitment(doc.sha256, crypto.unwrap_key(kek, doc.salt_enc))
            if (await run_in_threadpool(chain.verify, c))[0]:
                continue
            r = await run_in_threadpool(chain.register, c)
            reg.network, reg.contract = chain.network, chain.contract.address
            reg.tx_hash, reg.block, reg.block_time = r.tx_hash, r.block, datetime.fromtimestamp(r.block_time, UTC)
            await db.commit()  # row by row: a failure part-way keeps what already landed
            n += 1
    return n


def make_pdf(lines: list[str]) -> bytes:
    """A one-page synthetic lab report with a real text layer (Helvetica, one line per entry)."""
    esc = lambda s: s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")  # noqa: E731
    content = "BT /F1 11 Tf 16 TL 50 780 Td " + " ".join(f"({esc(line)}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out
