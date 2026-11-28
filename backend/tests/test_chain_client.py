"""The chain client's RPC budget and guard rails (plan 06 §4), against a scripted JSON-RPC node,
so every request the client makes is counted exactly and no real chain is needed."""

import pytest
import requests
from web3 import Web3
from web3.providers.base import JSONBaseProvider

from app import dev, main
from app.core import chain as chainlib
from app.core.config import Settings

ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
GWEI = 10**9
ROOT = b"\x11" * 32
SEND, RECEIPT, NONCE, FEES = "eth_sendRawTransaction", "eth_getTransactionReceipt", "eth_getTransactionCount", "eth_feeHistory"


class Clock:
    def __init__(self):
        self.now, self.sleeps = 1000.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class FakeNode(JSONBaseProvider):
    def __init__(self, chain_id=31337, code="0x6001", base_fee=GWEI, reward=0):
        super().__init__()
        self.chain_id, self.code, self.base_fee, self.reward = chain_id, code, base_fee, reward
        self.send_errors: list[str] = []
        self.pending_polls = 0  # receipt polls that find nothing before the block is "mined"
        self.logs = True

    def make_request(self, method, params):
        if method == SEND:
            if self.send_errors:
                return {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": self.send_errors.pop(0)}}
            result = Web3.keccak(hexstr=params[0]).to_0x_hex()
        elif method == RECEIPT:
            if self.pending_polls:
                self.pending_polls -= 1
                result = None
            else:
                result = self._receipt(params[0])
        else:
            result = {
                "eth_chainId": hex(self.chain_id),
                "eth_getCode": self.code,
                NONCE: "0x7",
                FEES: {"oldestBlock": "0x1", "baseFeePerGas": [hex(self.base_fee)] * 2, "gasUsedRatio": [0.5], "reward": [[hex(self.reward)]]},
            }[method]
        return {"jsonrpc": "2.0", "id": 1, "result": result}

    def _receipt(self, tx_hash):
        block = {"blockHash": "0x" + "22" * 32, "blockNumber": "0x9", "transactionHash": tx_hash, "transactionIndex": "0x0"}
        log = {
            **block,
            "address": ADDRESS,
            "topics": [Web3.keccak(text="RootAnchored(bytes32,address,uint64)").to_0x_hex(), "0x" + ROOT.hex(), "0x" + "00" * 12 + "33" * 20],
            "data": "0x" + (1_795_000_000).to_bytes(32, "big").hex(),
            "logIndex": "0x0",
            "removed": False,
        }
        return {
            **block,
            "from": "0x" + "33" * 20,
            "to": ADDRESS,
            "cumulativeGasUsed": "0xbc9b",
            "gasUsed": "0xbc9b",
            "effectiveGasPrice": hex(GWEI),
            "contractAddress": None,
            "logs": [log] if self.logs else [],
            "logsBloom": "0x" + "00" * 256,
            "status": "0x1",
            "type": "0x2",
        }


def fake_chain(node=None, *, clock=None, per_minute=None, chain_id=31337, **options):
    node, clock = node or FakeNode(chain_id=chain_id), clock or Clock()
    gate = chainlib.RpcGate(per_minute, clock=clock, sleep=clock.sleep)
    return chainlib.chain_at(
        chainlib.connect(node, gate),
        ADDRESS,
        chainlib.hardhat_account(1),
        network=chainlib.HARDHAT_NETWORK,
        chain_id=chain_id,
        gate=gate,
        clock=clock,
        sleep=clock.sleep,
        **options,
    )


# ---- budgets (§4.2) -----------------------------------------------------------------------------


def test_the_first_anchor_pays_for_the_startup_checks_once_and_later_ones_only_send_and_poll():
    chain = fake_chain()
    anchored = chain.anchor_root(ROOT)
    assert anchored.block == 9 and anchored.block_time == 1_795_000_000  # from the log: no getBlock
    assert dict(chain.gate.calls) == {"eth_chainId": 1, "eth_getCode": 1, NONCE: 1, FEES: 1, SEND: 1, RECEIPT: 1}

    chain.gate.calls.clear()
    chain.anchor_root(ROOT)
    assert dict(chain.gate.calls) == {SEND: 1, RECEIPT: 1}


def test_receipts_are_polled_once_per_block_time():
    node, clock = FakeNode(), Clock()
    chain = fake_chain(node, clock=clock, block_time_s=2.0)
    node.pending_polls = 2
    chain.anchor_root(ROOT)
    assert chain.gate.calls[RECEIPT] == 3 and clock.sleeps == [2.0, 2.0, 2.0]


def test_fees_are_reused_for_a_minute():
    clock = Clock()
    chain = fake_chain(clock=clock, block_time_s=2.0)
    chain.anchor_root(ROOT)
    chain.anchor_root(ROOT)
    assert chain.gate.calls[FEES] == 1
    clock.now += 61
    chain.anchor_root(ROOT)
    assert chain.gate.calls[FEES] == 2


@pytest.mark.parametrize(("chain_id", "reward", "tip"), [(31337, 0, GWEI), (31337, 2 * GWEI, 2 * GWEI), (80002, GWEI, 30 * GWEI)])
def test_the_tip_never_goes_below_the_network_floor(chain_id, reward, tip):
    chain = fake_chain(FakeNode(chain_id=chain_id, reward=reward), chain_id=chain_id)
    assert chain.fees() == {"maxPriorityFeePerGas": tip, "maxFeePerGas": 2 * GWEI + tip}


def test_the_fee_cap_limits_the_offer_and_refuses_a_fee_it_cannot_cover():
    assert fake_chain(FakeNode(base_fee=150 * GWEI)).fees()["maxFeePerGas"] == 200 * GWEI
    chain = fake_chain(FakeNode(base_fee=500 * GWEI))
    with pytest.raises(RuntimeError, match="MAX_FEE_GWEI"):
        chain.anchor_root(ROOT)
    assert chain.gate.calls[SEND] == 0  # a transaction that can't be mined is never sent


# ---- nonce --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "message", ["Transaction nonce too low. Expected nonce to be at least 9 but got 7.", "nonce too low", "Invalid transaction nonce: Expected 9, but got 7"]
)
def test_the_nonce_is_read_again_only_when_it_is_stale(message):
    node = FakeNode()
    chain = fake_chain(node)
    chain.anchor_root(ROOT)
    node.send_errors = [message]
    chain.anchor_root(ROOT)
    assert chain.gate.calls[NONCE] == 2 and chain.gate.calls[SEND] == 3


def test_other_send_errors_are_not_retried():
    node = FakeNode()
    chain = fake_chain(node)
    chain.anchor_root(ROOT)
    node.send_errors = ["insufficient funds for gas * price + value"]
    with pytest.raises(Exception, match="insufficient funds"):
        chain.anchor_root(ROOT)
    chain.anchor_root(ROOT)
    assert chain.gate.calls[NONCE] == 1 and chain.gate.calls[SEND] == 3


def test_a_transaction_that_never_arrives_does_not_leave_a_nonce_gap():
    node = FakeNode()
    chain = fake_chain(node, block_time_s=2.0)
    node.pending_polls = 10_000
    with pytest.raises(TimeoutError):
        chain.anchor_root(ROOT)
    node.pending_polls = 0
    chain.anchor_root(ROOT)
    assert chain.gate.calls[NONCE] == 2  # it may have been dropped, so ask the node again


def test_success_without_the_registry_event_is_a_failure():
    node = FakeNode()
    node.logs = False  # e.g. REGISTRY_ADDRESS points at something that isn't the registry
    with pytest.raises(RuntimeError, match="REGISTRY_ADDRESS"):
        fake_chain(node).anchor_root(ROOT)


# ---- startup checks -----------------------------------------------------------------------------


def test_a_chain_id_mismatch_is_refused_before_anything_is_sent():
    chain = fake_chain(FakeNode(chain_id=80002))  # configured for 31337
    with pytest.raises(chainlib.ChainConfigError, match="80002"):
        chain.anchor_root(ROOT)
    assert chain.gate.calls[SEND] == 0


def test_a_missing_contract_is_refused():
    with pytest.raises(chainlib.ContractMissing):
        fake_chain(FakeNode(code="0x")).ensure_checked()


@pytest.mark.anyio
async def test_startup_refuses_a_misconfigured_chain(monkeypatch):
    chain = fake_chain(FakeNode(chain_id=1))
    chain.network = "polygon-amoy"
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    with pytest.raises(chainlib.ChainConfigError):
        await main.start_chain()


@pytest.mark.anyio
async def test_startup_survives_an_unreachable_rpc(monkeypatch):
    class Down(FakeNode):
        def make_request(self, method, params):
            raise requests.ConnectionError("down")

    chain = fake_chain(Down())
    chain.network = "polygon-amoy"
    monkeypatch.setattr(chainlib, "get_chain", lambda: chain)
    await main.start_chain()  # an outage must not take the API down; checked again before sending


def key(i):
    return chainlib.hardhat_account(i).key.to_0x_hex()


@pytest.mark.parametrize("index", [0, 1, 19])
def test_a_hardhat_default_key_is_refused_off_chain_31337(index):
    with pytest.raises(RuntimeError, match="Hardhat"):
        dev.check_settings(Settings(chain_rpc_url="https://rpc.example", relayer_private_key=key(index), chain_id=80002))


def test_a_hardhat_key_is_fine_on_a_local_node_and_other_keys_anywhere():
    dev.check_settings(Settings(chain_rpc_url="http://127.0.0.1:8545", relayer_private_key=key(1), chain_id=31337))
    dev.check_settings(Settings(chain_rpc_url="https://rpc.example", relayer_private_key="0x" + "5a" * 32, chain_id=80002))


def test_a_local_hardhat_chain_is_refused_with_a_shared_database():
    with pytest.raises(RuntimeError, match="SQLite"):
        dev.check_settings(Settings(chain_rpc_url="http://127.0.0.1:8545", chain_id=31337, database_url="postgresql+asyncpg://u:p@db.example.com/x"))


def test_a_bad_relayer_key_is_refused_without_repeating_it():
    with pytest.raises(RuntimeError, match="RELAYER_PRIVATE_KEY") as caught:
        dev.check_settings(Settings(relayer_private_key="0xnot-a-key-SECRET"))
    assert "SECRET" not in str(caught.value) and caught.value.__suppress_context__


@pytest.mark.parametrize(
    ("owner", "relayer", "chain_id", "node_chain_id", "message"),
    [
        (5, 5, 31337, 31337, "different"),
        (0, 1, 80002, 80002, "Hardhat"),
        (0, 1, 31337, 80002, "80002"),
    ],
)
def test_deploy_refuses_unsafe_setups_before_sending(owner, relayer, chain_id, node_chain_id, message):
    gate = chainlib.RpcGate()
    w3 = chainlib.connect(FakeNode(chain_id=node_chain_id), gate)
    with pytest.raises(chainlib.ChainConfigError, match=message):
        # Lower case, so "different accounts" must compare addresses, not their spelling.
        chainlib.deploy(w3, chainlib.hardhat_account(owner), chainlib.hardhat_account(relayer).address.lower(), chain_id=chain_id, gate=gate)
    assert gate.calls[SEND] == 0


# ---- guard rails (§4.3) -------------------------------------------------------------------------


def gate_with_clock(per_minute=None):
    clock = Clock()
    return chainlib.RpcGate(per_minute, clock=clock, sleep=clock.sleep), clock


def test_the_token_bucket_makes_callers_wait_past_the_limit():
    gate, clock = gate_with_clock(60)
    for _ in range(60):
        gate.take()
    assert clock.sleeps == []
    gate.take()
    assert sum(clock.sleeps) == pytest.approx(1.0)


def test_a_caller_serving_a_request_fails_fast_instead_of_waiting():
    gate, clock = gate_with_clock(1)
    gate.take()
    with gate.no_wait(), pytest.raises(chainlib.RpcBudgetExceeded):
        gate.take()
    assert clock.sleeps == []


def http_429():
    response = requests.Response()
    response.status_code = 429
    return requests.HTTPError("429 Too Many Requests", response=response)


def limited_node(failures, kind):
    seen = []

    def inner(method, params):
        seen.append(method)
        if len(seen) <= failures:
            if kind == "http":
                raise http_429()
            return {"error": {"code": -32005, "message": "limit exceeded"}}
        return {"result": "0x1"}

    return inner, seen


@pytest.mark.parametrize("kind", ["http", "json-rpc"])
def test_rate_limits_back_off_exponentially_with_jitter(kind):
    gate, clock = gate_with_clock()
    inner, seen = limited_node(3, kind)
    assert gate.request(inner, "eth_chainId", []) == {"result": "0x1"}
    assert len(seen) == 4 and gate.calls["eth_chainId"] == 4  # every retry is a counted request
    first, second, third = clock.sleeps
    assert 0.5 <= first <= 1 and 1 <= second <= 2 and 2 <= third <= 4


def test_rate_limit_retries_give_up():
    gate, clock = gate_with_clock()
    inner, seen = limited_node(100, "http")
    with pytest.raises(requests.HTTPError):
        gate.request(inner, "eth_chainId", [])
    assert len(seen) == 5 and len(clock.sleeps) == 4


def test_a_fail_fast_caller_does_not_back_off():
    gate, clock = gate_with_clock()
    inner, seen = limited_node(100, "http")
    with gate.no_wait(), pytest.raises(requests.HTTPError):
        gate.request(inner, "eth_call", [])
    assert len(seen) == 1 and clock.sleeps == []


def test_other_http_errors_are_not_retried():
    gate, clock = gate_with_clock()

    def inner(method, params):
        response = requests.Response()
        response.status_code = 500
        raise requests.HTTPError("500", response=response)

    with pytest.raises(requests.HTTPError):
        gate.request(inner, "eth_chainId", [])
    assert gate.calls["eth_chainId"] == 1 and clock.sleeps == []


def test_http_uses_one_connection_a_10s_timeout_and_no_hidden_retries():
    provider = chainlib.http_provider("http://127.0.0.1:8545")
    assert provider.exception_retry_configuration is None  # web3 would retry a 429 at once, uncounted
    assert dict(provider.get_request_kwargs())["timeout"] == 10
    session = provider._request_session_manager._explicit_session
    assert session.get_adapter("https://rpc.example")._pool_maxsize == 1
