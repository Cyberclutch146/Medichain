"""DocumentRegistry client (Tech Spec §9): the API's relayer registers commitments; anyone can verify.

web3 calls are synchronous; routes run them in a worker thread. One relayer key, used by one
process at a time (see `_relayer_lock` in modules/chain.py)."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from eth_account import Account
from eth_account.messages import encode_typed_data
from eth_account.signers.local import LocalAccount
from web3 import Web3
from web3.contract import Contract

from app.core.config import get_settings

MEMORY_NETWORK = "local-evm"
ARTIFACT = json.loads((Path(__file__).resolve().parents[3] / "contracts" / "DocumentRegistry.json").read_text(encoding="utf-8"))


def commitment(sha256_hex: str, salt: bytes) -> bytes:
    """keccak256(sha256(file) ‖ salt): reveals nothing about the file without the salt."""
    return bytes(Web3.keccak(bytes.fromhex(sha256_hex) + salt))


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
    tx_hash: str
    block: int
    block_time: int  # unix seconds, from the block


@dataclass
class Chain:
    w3: Web3
    contract: Contract
    account: LocalAccount
    network: str

    def send(self, call) -> dict:
        """Sign and send a contract call from the relayer; raise if it reverts."""
        tx = call.build_transaction(
            {
                "from": self.account.address,
                "nonce": self.w3.eth.get_transaction_count(self.account.address, "pending"),
                "chainId": self.w3.eth.chain_id,
            }
        )
        signed = self.account.sign_transaction(tx)
        receipt = self.w3.eth.wait_for_transaction_receipt(self.w3.eth.send_raw_transaction(signed.raw_transaction), timeout=120)
        if receipt["status"] != 1:
            raise RuntimeError("Transaction reverted")
        return receipt

    def register(self, c: bytes) -> Registration:
        receipt = self.send(self.contract.functions.register(c))
        block = self.w3.eth.get_block(receipt["blockNumber"])
        return Registration(tx_hash=receipt["transactionHash"].to_0x_hex(), block=receipt["blockNumber"], block_time=block["timestamp"])

    def set_issuer(self, address: str, allowed: bool) -> dict:
        return self.send(self.contract.functions.setIssuer(Web3.to_checksum_address(address), allowed))

    def register_signed(self, c: bytes, issued_at: int, sig: bytes) -> Registration:
        receipt = self.send(self.contract.functions.registerSigned(c, issued_at, sig))
        block = self.w3.eth.get_block(receipt["blockNumber"])
        return Registration(tx_hash=receipt["transactionHash"].to_0x_hex(), block=receipt["blockNumber"], block_time=block["timestamp"])

    def verify(self, c: bytes) -> tuple[bool, str, int]:
        ok, registrar, ts = self.contract.functions.verify(c).call()
        return ok, registrar, ts

    def issuer_of(self, c: bytes) -> tuple[str, int]:
        issuer, issued_at = self.contract.functions.issuerOf(c).call()
        return issuer, issued_at

    def anchor_root(self, root: bytes) -> Registration:
        receipt = self.send(self.contract.functions.anchorRoot(root))
        block = self.w3.eth.get_block(receipt["blockNumber"])
        return Registration(tx_hash=receipt["transactionHash"].to_0x_hex(), block=receipt["blockNumber"], block_time=block["timestamp"])

    def root_timestamp(self, root: bytes) -> int:
        return int(self.contract.functions.roots(root).call())


def deploy(w3: Web3, owner: LocalAccount, network: str) -> Chain:
    """Deploy the registry and allow `owner` (the relayer) to register. Used by tests and scripts/deploy_contract.py."""
    factory = w3.eth.contract(abi=ARTIFACT["abi"], bytecode=ARTIFACT["bytecode"])
    bootstrap = Chain(w3, factory, owner, network)
    receipt = bootstrap.send(factory.constructor())
    chain = Chain(w3, w3.eth.contract(address=receipt["contractAddress"], abi=ARTIFACT["abi"]), owner, network)
    chain.send(chain.contract.functions.setRegistrar(owner.address, True))
    return chain


@lru_cache
def get_chain() -> Chain | None:
    """The configured chain, or None when RPC URL, relayer key or registry address is missing."""
    s = get_settings()
    if s.chain_rpc_url == "memory":
        # Local demo: an in-process EVM (eth-tester, a dev dependency) with the registry freshly
        # deployed. It forgets everything on restart; app.dev.replay_memory_chain runs at startup.
        from web3 import EthereumTesterProvider

        w3 = Web3(EthereumTesterProvider())
        key = w3.provider.ethereum_tester.backend.account_keys[0]
        return deploy(w3, Account.from_key(key.to_bytes()), network=MEMORY_NETWORK)
    if not (s.chain_rpc_url and s.relayer_private_key and s.registry_address):
        return None
    w3 = Web3(Web3.HTTPProvider(s.chain_rpc_url, request_kwargs={"timeout": 30}))
    contract = w3.eth.contract(address=Web3.to_checksum_address(s.registry_address), abi=ARTIFACT["abi"])
    return Chain(w3, contract, Account.from_key(s.relayer_private_key), s.chain_network)
