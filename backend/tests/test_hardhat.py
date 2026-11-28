"""The chain client against a real Hardhat node: `npm run node` in contracts/, then pytest.

Skipped when no node answers, unless REQUIRE_HARDHAT=1 (CI). That setting also enables the restart
test, which needs a fresh node (CI starts one) and skips on any other."""

import os

import pytest
import requests

from app import dev
from app.core import chain as chainlib

from .test_contract import client_for, reverts

pytestmark = pytest.mark.hardhat

URL = os.environ.get("HARDHAT_RPC_URL", "http://127.0.0.1:8545")
REQUIRED = os.environ.get("REQUIRE_HARDHAT") == "1"


def node_chain_id() -> int | None:
    try:
        r = requests.post(URL, json={"jsonrpc": "2.0", "id": 1, "method": "eth_chainId", "params": []}, timeout=2)
        return int(r.json()["result"], 16)
    except (requests.RequestException, KeyError, ValueError):
        return None


def at(address, account, gate=None):
    gate = gate or chainlib.RpcGate(600)
    w3 = chainlib.connect(chainlib.http_provider(URL), gate)
    return chainlib.chain_at(w3, address, account, network=chainlib.HARDHAT_NETWORK, chain_id=31337, gate=gate)


@pytest.fixture(scope="module")
def chain():
    if node_chain_id() != 31337:
        if REQUIRED:
            pytest.fail(f"REQUIRE_HARDHAT=1 but no Hardhat node (chain 31337) answers at {URL}")
        pytest.skip(f"no Hardhat node at {URL}")
    # Accounts 10 and 11, so the demo's owner (0) and relayer (1) are left alone.
    owner, relayer = chainlib.hardhat_account(10), chainlib.hardhat_account(11)
    gate = chainlib.RpcGate(600)
    w3 = chainlib.connect(chainlib.http_provider(URL), gate)
    address = chainlib.deploy(w3, owner, relayer.address, chain_id=31337, gate=gate)
    return at(address, relayer, gate)


def test_a_single_anchor_stays_in_the_rpc_budget(chain, capsys):
    fresh = at(chain.contract.address, chain.account)  # nothing cached yet
    fresh.anchor_root(os.urandom(32))
    first = dict(fresh.gate.calls)
    fresh.gate.calls.clear()
    anchored = fresh.anchor_root(os.urandom(32))
    steady = dict(fresh.gate.calls)
    with capsys.disabled():
        print(f"\nfirst anchor RPC calls: {first}\nsteady anchor RPC calls: {steady}")

    assert anchored.block_time > 0
    assert {k: first[k] for k in ("eth_chainId", "eth_getCode", "eth_getTransactionCount", "eth_feeHistory", "eth_sendRawTransaction")} == {
        "eth_chainId": 1, "eth_getCode": 1, "eth_getTransactionCount": 1, "eth_feeHistory": 1, "eth_sendRawTransaction": 1,
    }  # fmt: skip
    assert set(steady) == {"eth_sendRawTransaction", "eth_getTransactionReceipt"}
    assert steady["eth_sendRawTransaction"] == 1 and steady["eth_getTransactionReceipt"] <= 3


def test_a_real_revert_keeps_its_reason_and_a_stale_nonce_recovers(chain):
    root = os.urandom(32)
    chain.anchor_root(root)
    with reverts("AlreadyAnchored"):
        chain.anchor_root(root)
    chain._nonce -= 1  # as if another process had used it
    chain.anchor_root(os.urandom(32))
    with reverts("NotRegistrar"):
        client_for(chain, chainlib.hardhat_account(12)).register(os.urandom(32))


@pytest.mark.anyio
@pytest.mark.skipif(not REQUIRED, reason="needs a fresh node; runs with REQUIRE_HARDHAT=1")
async def test_a_restarted_node_is_redeployed_at_the_same_address(chain, client):
    """A fresh node stands in for a restarted one. Hardhat 3 has no `hardhat_reset` (it answers
    with a JSON-RPC error inside an HTTP 200, which this test used to miss), so on a node where
    account 0 already deployed, e.g. the one `med` runs, the test skips instead of failing."""
    registry = "0x5FbDB2315678afecb367f032d93F642f64180aa3"  # account 0's first deployment, where `med` puts the demo registry
    code = requests.post(URL, json={"jsonrpc": "2.0", "id": 1, "method": "eth_getCode", "params": [registry, "latest"]}, timeout=10).json()["result"]
    if code not in ("0x", "0x0"):
        pytest.skip("needs a fresh Hardhat node: account 0 has already deployed on this one (is `med` running?)")
    local = at(registry, chainlib.hardhat_account(1))
    with pytest.raises(chainlib.ContractMissing):
        local.ensure_checked()

    await dev.restore_local_chain(local)

    local.ensure_checked()
    assert local.register(os.urandom(32)).tx_hash
    assert local.contract.functions.owner().call() == chainlib.hardhat_account(0).address
    assert local.contract.functions.registrars(chainlib.hardhat_account(0).address).call() is False
