"""Lab-signed issuance (POST /issuer/documents) and copy matching tests (B2)."""

import hashlib
import os
import uuid
from datetime import UTC, datetime

import pytest
from eth_account import Account

from app.core import chain as chainlib
from app.db.models import Institution, InstitutionMember
from app.db.session import SessionLocal
from app.modules.issuer import DEMO_LAB_ADDRESS, DEMO_LAB_NAME, DEMO_LAB_PRIVATE_KEY

from .conftest import auth, make_token
from .test_analytics import SEPT
from .test_consents import sign_in
from .test_contract import client_for, local_chain

pytestmark = pytest.mark.anyio


@pytest.fixture
def evm(monkeypatch):
    chain, owner, _ = local_chain()
    chain.owner = client_for(chain, owner)  # the registry owner, who alone allowlists labs
    chain.owner.set_issuer(DEMO_LAB_ADDRESS, True)
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    return chain


async def test_lab_issues_signed_report_by_phone_and_abha_and_matches_patient_upload(client, evm):
    patient_id = str(uuid.uuid4())
    staff_id = str(uuid.uuid4())
    patient = make_token(patient_id, email=None, phone="+919811122233")
    staff = make_token(staff_id, role="lab")
    stranger = make_token()

    await sign_in(client, patient)
    await sign_in(client, staff)
    await sign_in(client, stranger)
    await client.put(
        "/api/v1/me/profile",
        headers=auth(patient),
        json={"full_name": "Asha Sharma", "abha_number": "12-3456-7890-1234"},
    )

    inst_id = uuid.uuid4()
    async with SessionLocal() as db:
        db.add(
            Institution(
                id=inst_id,
                kind="lab",
                name=DEMO_LAB_NAME,
                accreditation="NABL-DEMO-01",
                signing_address=DEMO_LAB_ADDRESS,
                verified_at=datetime.now(UTC),
            )
        )
        await db.flush()
        db.add(InstitutionMember(institution_id=inst_id, user_id=uuid.UUID(staff_id), role="issuer"))
        await db.commit()

    # Non-members are refused.
    assert (
        await client.post(
            "/api/v1/issuer/documents",
            headers=auth(stranger),
            files={"file": ("lab.pdf", SEPT, "application/pdf")},
            data={"title": "Lab issued", "patient_phone": "+919811122233"},
        )
    ).status_code == 403

    # Demo lab issues directly by phone using its synthetic key.
    res = await client.post(
        "/api/v1/issuer/documents",
        headers=auth(staff),
        files={"file": ("lab.pdf", SEPT, "application/pdf")},
        data={"title": "HbA1c Sept (Demo Lab)", "patient_phone": "+91 98111 22233", "doc_date": "2026-09-04"},
    )
    assert res.status_code == 201, res.text
    issued_doc = res.json()
    assert issued_doc["issuer_verified"] is True
    assert issued_doc["issuer_address"] == DEMO_LAB_ADDRESS
    assert issued_doc["status"] == "registered"

    ver = (await client.get(f"/api/v1/documents/{issued_doc['id']}/verification", headers=auth(patient))).json()
    assert ver["issuer_verified"] is True
    assert ver["issuer_name"] == DEMO_LAB_NAME
    assert evm.issuer_of(bytes.fromhex(ver["commitment"].removeprefix("0x")))[0] == DEMO_LAB_ADDRESS

    # External lab signs with explicit EIP-712 signature and delivers by ABHA number.
    ext_key = "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"
    ext_addr = Account.from_key(ext_key).address
    evm.owner.set_issuer(ext_addr, True)
    ext_inst_id = uuid.uuid4()
    ext_staff_id = str(uuid.uuid4())
    ext_staff = make_token(ext_staff_id, role="lab")
    await sign_in(client, ext_staff)
    async with SessionLocal() as db:
        db.add(Institution(id=ext_inst_id, kind="lab", name="Apollo Diagnostics", signing_address=ext_addr, verified_at=datetime.now(UTC)))
        await db.flush()
        db.add(InstitutionMember(institution_id=ext_inst_id, user_id=uuid.UUID(ext_staff_id), role="issuer"))
        await db.commit()

    salt = os.urandom(32)
    issued_dt = datetime(2026, 9, 5, 10, 0, tzinfo=UTC)
    c = chainlib.commitment(hashlib.sha256(SEPT).hexdigest(), salt)
    sig = chainlib.sign_issuance(ext_key, evm.w3.eth.chain_id, evm.contract.address, c, int(issued_dt.timestamp()))
    by_abha = await client.post(
        "/api/v1/issuer/documents",
        headers=auth(ext_staff),
        files={"file": ("lab2.pdf", SEPT, "application/pdf")},
        data={"title": "HbA1c ABHA", "abha_number": "12-3456-7890-1234"},
    )
    assert by_abha.status_code == 422  # self-entered ABHA numbers are not proof of identity
    res2 = await client.post(
        "/api/v1/issuer/documents",
        headers=auth(ext_staff),
        files={"file": ("lab2.pdf", SEPT, "application/pdf")},
        data={
            "title": "HbA1c external lab",
            "patient_phone": "+919811122233",
            "issued_at": issued_dt.isoformat(),
            "salt_hex": salt.hex(),
            "signature": "0x" + sig.hex(),
        },
    )
    assert res2.status_code == 201, res2.text
    assert res2.json()["issuer_verified"] is True and res2.json()["issuer_name"] == "Apollo Diagnostics"

    # Patient uploads their own copy of the exact same PDF -> automatically matched to the lab-signed issuance.
    copy_res = await client.post(
        "/api/v1/documents",
        headers=auth(patient),
        files={"file": ("copy.pdf", SEPT, "application/pdf")},
        data={"title": "My uploaded copy", "doc_date": "2026-09-04"},
    )
    assert copy_res.status_code == 201
    assert copy_res.json()["issuer_verified"] is True
    assert copy_res.json()["issuer_address"] == DEMO_LAB_ADDRESS
