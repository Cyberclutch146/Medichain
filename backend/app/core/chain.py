"""DocumentRegistry client (Tech Spec §9): the API's relayer writes commitments and batch roots;
anyone can verify.

This module owns every RPC call, because the RPC is a budget (plan 06 §4). web3's call-adding
middleware and hidden HTTP retries are off, and every request passes one gate (`RpcGate`) that
counts it, rate-limits it and backs off when the provider says to.

web3 calls are synchronous; routes run them in a worker thread. One relayer key, used by one
process at a time (`relayer_lock`)."""

import asyncio
import json
import random
import threading
import time
from collections import Counter
from collections.abc import Callable
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import requests
from eth_account import Account
from eth_account.messages import encode_typed_data
from eth_account.signers.local import LocalAccount
from requests.adapters import HTTPAdapter
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import TransactionNotFound
from web3.logs import DISCARD

from app.core.config import get_settings

MEMORY_NETWORK = "local-evm"
HARDHAT_NETWORK = "hardhat-local"
LOCAL_NETWORKS = (MEMORY_NETWORK, HARDHAT_NETWORK)  # throwaway chains that forget on restart
HARDHAT_CHAIN_ID = 31337
AMOY_CHAIN_ID = 80002
# Hardhat's published test mnemonic. Its keys are public, so they are only ever used on chain 31337.
HARDHAT_MNEMONIC = "test test test test test test test test test test test junk"

RPC_TIMEOUT_S = 10
RECEIPT_TIMEOUT_S = 120
FEE_TTL_S = 60
RATE_LIMIT_ATTEMPTS = 5
DEFAULT_GAS_LIMIT = 63_000  # the Hardhat gas report for anchorRoot (48,295) × 1.3
DEFAULT_MAX_FEE_WEI = 200 * 10**9
# Lowest tip offered, so an empty block's 0 can't leave a transaction unmined.
MIN_TIP_WEI = {AMOY_CHAIN_ID: 30 * 10**9}  # [VERIFY] Amoy's minimum; Polygon documents 25 gwei for mainnet only
DEFAULT_MIN_TIP_WEI = 10**9

_HERE = Path(__file__).resolve()
# The Docker image keeps contracts/ beside app/ (/app/contracts); the repository keeps it one level up.
_ARTIFACT_CANDIDATES = [parent / "contracts" / "DocumentRegistry.json" for parent in (_HERE.parents[2], _HERE.parents[3])]
ARTIFACT_PATH = next((path for path in _ARTIFACT_CANDIDATES if path.is_file()), _ARTIFACT_CANDIDATES[0])

ARTIFACT = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))


class ChainConfigError(RuntimeError):
    """The settings and the chain disagree: refuse to start rather than write to the wrong place."""


class ContractMissing(ChainConfigError):
    pass


class RpcBudgetExceeded(RuntimeError):
    pass


def commitment(sha256_hex: str, salt: bytes) -> bytes:
    """keccak256(sha256(file) ‖ salt): reveals nothing about the file without the salt."""
    return bytes(Web3.keccak(bytes.fromhex(sha256_hex) + salt))


AUDIT_HEAD_KIND = bytes([2])  # TECHNICAL §7.3: leaf kind 0x02 is an audit-log head


def audit_head_leaf(head: bytes) -> bytes:
    """keccak256(0x00 ‖ 0x02 ‖ head): the §7.3 leaf for an audit log's latest event hash. A single
    leaf is its own root, so it is anchored as is and anyone can check it with `roots(leaf)`."""
    return bytes(Web3.keccak(bytes([0]) + AUDIT_HEAD_KIND + head))


# shortcut: one relayer key per process, so nonces are serialised here; run several API
# workers and they can race on the nonce. Upgrade: a queue with one sender (Arq worker).
relayer_lock = asyncio.Lock()


@lru_cache
def hardhat_account(index: int) -> LocalAccount:
    """One of the 20 accounts every Hardhat node funds: 0 owns the local registry, 1 is its relayer."""
    Account.enable_unaudited_hdwallet_features()
    return Account.from_mnemonic(HARDHAT_MNEMONIC, account_path=f"m/44'/60'/0'/0/{index}")


def is_hardhat_address(address: str) -> bool:
    return any(hardhat_account(i).address == address for i in range(20))


# ---- the one way out to the RPC (§4.3) -----------------------------------------------------------


class RpcGate:
    """Every RPC request goes through here: counted by method, held to `per_minute` by a token
    bucket (None: unlimited, for the in-process chain), and retried with exponential backoff and
    jitter when the provider rate-limits."""

    def __init__(self, per_minute: int | None = None, *, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.per_minute, self.calls = per_minute, Counter()
        self._clock, self._sleep = clock, sleep
        self._tokens, self._last = float(per_minute or 0), clock()
        self._lock, self._thread = threading.Lock(), threading.local()

    @contextmanager
    def no_wait(self):
        """For calls made while a user waits for a page: fail at once instead of queueing."""
        self._thread.no_wait = True
        try:
            yield
        finally:
            self._thread.no_wait = False

    def _hurried(self) -> bool:
        return getattr(self._thread, "no_wait", False)

    def take(self) -> None:
        if self.per_minute is None:
            return
        while True:
            with self._lock:
                now = self._clock()
                self._tokens = min(self.per_minute, self._tokens + (now - self._last) * self.per_minute / 60)
                self._last = now
                if self._tokens >= 1 - 1e-9:
                    self._tokens -= 1
                    return
                wait = (1 - self._tokens) * 60 / self.per_minute
            if self._hurried():
                raise RpcBudgetExceeded("RPC_MAX_PER_MINUTE is used up")
            self._sleep(wait)

    def request(self, inner: Callable, method: str, params) -> dict:
        for attempt in range(RATE_LIMIT_ATTEMPTS):
            self.take()
            self.calls[method] += 1
            last = attempt == RATE_LIMIT_ATTEMPTS - 1 or self._hurried()
            try:
                response = inner(method, params)
            except requests.HTTPError as e:
                if getattr(e.response, "status_code", None) != 429 or last:
                    raise
            else:
                error = response.get("error")
                if not (isinstance(error, dict) and error.get("code") == -32005) or last:
                    return response
            self._sleep(2**attempt * (0.5 + random.random() / 2))


def connect(provider, gate: RpcGate) -> Web3:
    """A Web3 whose every request is one RPC call through `gate`."""
    inner = provider.make_request
    provider.make_request = lambda method, params: gate.request(inner, method, params)
    w3 = Web3(provider)
    w3.middleware_onion.clear()  # web3's defaults add calls (chain id, gas estimates) behind our back
    return w3


def http_provider(url: str):
    """One keep-alive connection per process, a 10 s timeout, and no retries but the gate's."""
    session = requests.Session()
    adapter = HTTPAdapter(pool_connections=1, pool_maxsize=1, pool_block=True)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return Web3.HTTPProvider(url, request_kwargs={"timeout": RPC_TIMEOUT_S}, session=session, exception_retry_configuration=None)


# ---- the client -----------------------------------------------------------------------------------


def _stale_nonce(error: Exception) -> bool:
    message = str(error).lower()  # Hardhat and geth say "nonce too low"; eth-tester "invalid transaction nonce"
    return "nonce too low" in message or "invalid transaction nonce" in message


def sign_issuance(private_key: str, chain_id: int, contract_address: str, c: bytes, issued_at: int) -> bytes:
    """EIP-712 signature for DocumentRegistry.registerSigned(commitment, issuedAt)."""
    typed = encode_typed_data(
        domain_data={
            "name": "MediChain DocumentRegistry",
            "version": "1",
            "chainId": chain_id,
            "verifyingContract": Web3.to_checksum_address(contract_address),
        },
        message_types={
            "SignedRegistration": [
                {"name": "commitment", "type": "bytes32"},
                {"name": "issuedAt", "type": "uint64"},
            ]
        },
        message_data={"commitment": c, "issuedAt": issued_at},
    )
    return bytes(Account.from_key(private_key).sign_message(typed).signature)


@dataclass
class Registration:
    tx_hash: str | None
    block: int | None
    block_time: int  # unix seconds, from the contract's event


@dataclass
class Chain:
    w3: Web3
    contract: Contract
    account: LocalAccount
    network: str
    chain_id: int
    gate: RpcGate
    block_time_s: float = 2.0  # how often to poll for a receipt
    gas_limit: int = DEFAULT_GAS_LIMIT
    max_fee_wei: int = DEFAULT_MAX_FEE_WEI
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    _checked: bool = False
    _nonce: int | None = None
    _fees: tuple[float, dict] | None = None
    _send_lock: threading.Lock = field(default_factory=threading.Lock)

    def ensure_checked(self) -> None:
        """Once per process: the RPC is the configured chain and the registry exists there."""
        if self._checked:
            return
        actual = self.w3.eth.chain_id
        if actual != self.chain_id:
            raise ChainConfigError(f"The RPC is chain {actual}, but CHAIN_ID is {self.chain_id}")
        if not self.w3.eth.get_code(self.contract.address):
            raise ContractMissing(f"No contract at REGISTRY_ADDRESS {self.contract.address} on chain {self.chain_id}")
        self._checked = True

    def fees(self) -> dict:
        """From one eth_feeHistory call, reused for a minute and capped by MAX_FEE_GWEI."""
        if self._fees and self.clock() - self._fees[0] < FEE_TTL_S:
            return self._fees[1]
        history = self.w3.eth.fee_history(1, "latest", [50])
        # The next block's base fee comes last. eth-tester gives an empty list on a fresh chain.
        base = (history["baseFeePerGas"] or [DEFAULT_MIN_TIP_WEI])[-1]
        reward = history["reward"][0][0] if history.get("reward") else 0
        tip = max(reward, MIN_TIP_WEI.get(self.chain_id, DEFAULT_MIN_TIP_WEI))
        if base + tip > self.max_fee_wei:
            raise RuntimeError("The network fee is above MAX_FEE_GWEI")
        fees = {"maxPriorityFeePerGas": tip, "maxFeePerGas": min(2 * base + tip, self.max_fee_wei)}
        self._fees = (self.clock(), fees)
        return fees

    def _estimate(self, to: str | None, data: str) -> int:
        """Raises the contract's own error when the call would revert."""
        call = {"from": self.account.address, "data": data}
        return self.w3.eth.estimate_gas(call | ({"to": to} if to else {}))

    def send(self, to: str | None, data: str, gas: int | None = None) -> dict:
        """Sign, send and wait for the receipt (to=None deploys). Gas is estimated only when not given."""
        if gas is None:
            gas = self._estimate(to, data) * 13 // 10
        tx = {"data": data, "value": 0, "gas": gas, "chainId": self.chain_id, **self.fees()} | ({"to": to} if to else {})
        with self._send_lock:
            for first in (True, False):
                if self._nonce is None:
                    self._nonce = self.w3.eth.get_transaction_count(self.account.address, "pending")
                signed = self.account.sign_transaction(tx | {"nonce": self._nonce})
                try:
                    tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
                except Exception as e:
                    if first and _stale_nonce(e):
                        self._nonce = None
                        continue
                    raise
                self._nonce += 1
                break
        return self._wait(tx_hash)

    def _wait(self, tx_hash) -> dict:
        deadline = self.clock() + RECEIPT_TIMEOUT_S
        while True:
            self.sleep(self.block_time_s)
            try:
                return self.w3.eth.get_transaction_receipt(tx_hash)
            except TransactionNotFound:
                if self.clock() >= deadline:
                    self._nonce = None  # it may have been dropped: ask again, or later ones queue behind the gap
                    raise TimeoutError("No receipt for the transaction yet") from None

    def _write(self, function: str, event: str, *args) -> Registration:
        self.ensure_checked()
        to, data = self.contract.address, self.contract.encode_abi(function, args=list(args))
        receipt = self.send(to, data, gas=self.gas_limit)
        if receipt["status"] != 1:
            needed = self._estimate(to, data)  # a real revert raises here, with its reason
            if needed > self.gas_limit:  # it ran out of gas: raise the limit and keep it
                self.gas_limit = needed * 13 // 10
                receipt = self.send(to, data, gas=self.gas_limit)
            if receipt["status"] != 1:
                raise RuntimeError("Transaction reverted")
        logs = getattr(self.contract.events, event)().process_receipt(receipt, errors=DISCARD)
        if not logs:  # a call to an address without this contract also "succeeds"
            raise RuntimeError(f"No {event} event: is REGISTRY_ADDRESS the registry?")
        return Registration(tx_hash=receipt["transactionHash"].to_0x_hex(), block=receipt["blockNumber"], block_time=logs[0]["args"]["timestamp"])

    def register(self, c: bytes) -> Registration:
        return self._write("register", "Registered", c)

    def register_signed(self, c: bytes, issued_at: int, sig: bytes) -> Registration:
        """A lab's EIP-712 signed issuance; the signer must be on the owner's issuer list."""
        return self._write("registerSigned", "Registered", c, issued_at, sig)

    def set_issuer(self, address: str, allowed: bool) -> dict:
        """Owner only: call on a client built with the owner's account."""
        self.ensure_checked()
        return self.send(self.contract.address, self.contract.encode_abi("setIssuer", args=[Web3.to_checksum_address(address), allowed]))

    def anchor_root(self, root: bytes) -> Registration:
        return self._write("anchorRoot", "RootAnchored", root)

    def verify(self, c: bytes, *, wait: bool = True) -> tuple[bool, str, int]:
        with nullcontext() if wait else self.gate.no_wait():
            self.ensure_checked()
            ok, registrar, ts = self.contract.functions.verify(c).call()
        return ok, registrar, ts

    def issuer_of(self, c: bytes) -> tuple[str, int]:
        issuer, issued_at = self.contract.functions.issuerOf(c).call()
        return issuer, issued_at

    def root_timestamp(self, root: bytes, *, wait: bool = True) -> int:
        with nullcontext() if wait else self.gate.no_wait():
            self.ensure_checked()
            return int(self.contract.functions.roots(root).call())


def chain_at(w3: Web3, address: str, account: LocalAccount, **options) -> Chain:
    """A client for the registry at `address`; `options` are Chain's other fields."""
    return Chain(w3, w3.eth.contract(address=Web3.to_checksum_address(address), abi=ARTIFACT["abi"]), account, **options)


def deploy(w3: Web3, owner: LocalAccount, relayer: str, *, chain_id: int, gate: RpcGate, issuers: tuple[str, ...] = (), **options) -> str:
    """Deploy the registry with `owner` and allow only the `relayer` address to write; returns the
    contract address. The owner is a cold key: the API never holds it (except on a local chain)."""
    relayer = Web3.to_checksum_address(relayer)
    if owner.address == relayer:
        raise ChainConfigError("The owner and the relayer must be different accounts")
    if chain_id != HARDHAT_CHAIN_ID and (is_hardhat_address(owner.address) or is_hardhat_address(relayer)):
        raise ChainConfigError("Hardhat's default accounts are public; use them on chain 31337 only")
    actual = w3.eth.chain_id
    if actual != chain_id:
        raise ChainConfigError(f"The RPC is chain {actual}, but CHAIN_ID is {chain_id}")
    factory = w3.eth.contract(abi=ARTIFACT["abi"], bytecode=ARTIFACT["bytecode"])
    sender = Chain(w3, factory, owner, "deploy", chain_id, gate, **options)
    receipt = sender.send(None, factory.constructor().data_in_transaction)
    if receipt["status"] != 1:
        raise RuntimeError("Deployment failed")
    address = receipt["contractAddress"]
    allow = w3.eth.contract(address=address, abi=ARTIFACT["abi"]).encode_abi("setRegistrar", args=[relayer, True])
    if sender.send(address, allow)["status"] != 1:
        raise RuntimeError("setRegistrar failed")
    registry = w3.eth.contract(address=address, abi=ARTIFACT["abi"])
    for issuer in issuers:
        if sender.send(address, registry.encode_abi("setIssuer", args=[Web3.to_checksum_address(issuer), True]))["status"] != 1:
            raise RuntimeError("setIssuer failed")
    return address


def redeploy_local(chain: Chain) -> None:
    """A local node forgets everything when it stops. Deploy again with Hardhat's account 0, which
    on a fresh node lands on the same address as before."""
    address = deploy(
        chain.w3,
        hardhat_account(0),
        chain.account.address,
        chain_id=chain.chain_id,
        gate=chain.gate,
        block_time_s=chain.block_time_s,
        max_fee_wei=chain.max_fee_wei,
    )
    if address != chain.contract.address:
        raise ContractMissing(f"Redeployed at {address}, not REGISTRY_ADDRESS {chain.contract.address}. Restart the local node.")
    chain._nonce, chain._checked = None, True


@lru_cache
def get_chain() -> Chain | None:
    """The configured chain, or None when RPC URL, relayer key or registry address is missing.
    Makes no RPC call (except to build the in-process chain); `ensure_checked` runs the checks."""
    s = get_settings()
    if s.chain_rpc_url == "memory":
        # Local demo without Node: an in-process EVM (eth-tester, a dev dependency) with the registry
        # freshly deployed. It forgets everything on restart; app.dev replays it at startup.
        from web3 import EthereumTesterProvider

        gate = RpcGate()
        w3 = connect(EthereumTesterProvider(), gate)
        owner, relayer = (Account.from_key(k.to_bytes()) for k in w3.provider.ethereum_tester.backend.account_keys[:2])
        chain_id = w3.eth.chain_id
        # Hardhat #1 is also the demo lab's signing key (modules/issuer.py); on a Hardhat node it is the relayer.
        address = deploy(w3, owner, relayer.address, chain_id=chain_id, gate=gate, block_time_s=0, issuers=(hardhat_account(1).address,))
        return chain_at(w3, address, relayer, network=MEMORY_NETWORK, chain_id=chain_id, gate=gate, block_time_s=0, _checked=True)
    if not (s.chain_rpc_url and s.relayer_private_key and s.registry_address):
        return None
    gate = RpcGate(s.rpc_max_per_minute)
    return chain_at(
        connect(http_provider(s.chain_rpc_url), gate),
        s.registry_address,
        Account.from_key(s.relayer_private_key),
        network=HARDHAT_NETWORK if s.chain_id == HARDHAT_CHAIN_ID else s.chain_network,
        chain_id=s.chain_id,
        gate=gate,
        block_time_s=s.chain_block_time_s,
        gas_limit=s.anchor_gas_limit,
        max_fee_wei=int(s.max_fee_gwei * 10**9),
    )
