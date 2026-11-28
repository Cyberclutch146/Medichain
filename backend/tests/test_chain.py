"""Confirm → register on chain → verify, end to end on an in-process EVM."""

import hashlib

import pytest
from web3 import Web3

from app.core import chain as chainlib

from .conftest import auth, make_token
from .test_consents import grant, sign_in
from .test_contract import local_chain
from .test_documents import PDF, upload

pytestmark = pytest.mark.anyio


@pytest.fixture
def evm(monkeypatch):
    chain, *_ = local_chain()
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    return chain


async def confirm(client, token, doc_id):
    return await client.post(f"/api/v1/documents/{doc_id}/confirm", headers=auth(token))


async def test_confirm_registers_and_anyone_with_the_salt_can_check_the_file(client, evm):
    asha = make_token()
    doc = (await upload(client, asha)).json()
    r = await confirm(client, asha, doc["id"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "registered"
    assert body["registration"]["network"] == "local-evm"
    assert body["registration"]["tx_hash"].startswith("0x")

    v = (await client.get(f"/api/v1/documents/{doc['id']}/verification", headers=auth(asha))).json()
    assert v["on_chain"]["registered"] is True
    assert v["on_chain"]["registrar"] == evm.account.address

    # What the browser does: hash the file it downloaded, add the salt, read the contract.
    file = (await client.get(f"/api/v1/documents/{doc['id']}/file", headers=auth(asha))).content
    recomputed = Web3.keccak(hashlib.sha256(file).digest() + bytes.fromhex(v["salt"]))
    assert recomputed.hex().removeprefix("0x") == v["commitment"].removeprefix("0x")
    assert evm.verify(bytes(recomputed))[0] is True

    tampered = Web3.keccak(hashlib.sha256(file.replace(b"Glycemic", b"Glycaemic")).digest() + bytes.fromhex(v["salt"]))
    assert evm.verify(bytes(tampered))[0] is False


async def test_confirm_is_idempotent(client, evm):
    asha = make_token()
    doc = (await upload(client, asha)).json()
    first = (await confirm(client, asha, doc["id"])).json()
    second = (await confirm(client, asha, doc["id"])).json()
    assert second["status"] == "registered"
    assert second["registration"]["tx_hash"] == first["registration"]["tx_hash"]


async def test_chain_outage_leaves_the_document_pending_and_a_retry_registers_it(client, monkeypatch):
    asha = make_token()
    doc = (await upload(client, asha)).json()

    class Down:
        network = "polygon-amoy"

        def verify(self, c):
            raise ConnectionError("rpc down")

        register = verify

    monkeypatch.setattr(chainlib, "get_chain", lambda: Down())
    pending = await confirm(client, asha, doc["id"])
    assert pending.status_code == 200 and pending.json()["status"] == "registration_pending"
    assert pending.json()["registration"] is None

    chain, *_ = local_chain()
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    assert (await confirm(client, asha, doc["id"])).json()["status"] == "registered"


async def test_unconfigured_chain_is_pending_not_an_error(client, monkeypatch):
    monkeypatch.setattr(chainlib, "get_chain", lambda: None)
    asha = make_token()
    doc = (await upload(client, asha)).json()
    assert (await confirm(client, asha, doc["id"])).json()["status"] == "registration_pending"
    v = (await client.get(f"/api/v1/documents/{doc['id']}/verification", headers=auth(asha))).json()
    assert v["on_chain"] is None and v["commitment"]


async def test_a_spent_rpc_budget_does_not_stall_the_verification_read(client, evm):
    asha = make_token()
    doc = (await upload(client, asha)).json()
    await confirm(client, asha, doc["id"])

    def no_sleeping(seconds):
        raise AssertionError(f"a page load waited {seconds} s for an RPC token")

    gate = evm.gate
    gate.per_minute, gate._tokens, gate._last, gate._sleep = 1, 0, gate._clock(), no_sleeping
    r = await client.get(f"/api/v1/documents/{doc['id']}/verification", headers=auth(asha))
    assert r.status_code == 200 and r.json()["on_chain"] is None and r.json()["registration"]


async def test_who_may_confirm_and_verify(client, evm):
    asha, rao, ravi = make_token(), make_token(role="doctor"), make_token()
    rao_id = await sign_in(client, rao)
    doc = (await upload(client, asha)).json()

    assert (await confirm(client, rao, doc["id"])).status_code == 403  # only patients confirm
    assert (await confirm(client, ravi, doc["id"])).status_code == 404  # and only their own

    path = f"/api/v1/documents/{doc['id']}/verification"
    assert (await client.get(path, headers=auth(rao))).status_code == 404
    await grant(client, asha, rao_id)
    assert (await client.get(path, headers=auth(rao))).status_code == 200  # consent lets the doctor check it
    log = (await client.get("/api/v1/access-log", headers=auth(asha))).json()
    assert log["events"][0]["action"] == "verify" and log["events"][0]["actor_role"] == "doctor"
