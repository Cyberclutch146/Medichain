"""DocumentRegistry.sol on an in-process EVM (py-evm): register, verify, and every refusal."""

import json
from contextlib import contextmanager
from pathlib import Path

import pytest
from eth_account import Account
from web3 import EthereumTesterProvider, Web3

from app.core import chain as chainlib


@contextmanager
def reverts(name: str):
    """The call fails with the contract's custom error `name` (web3 shows its selector as hex or raw bytes)."""
    selector = bytes(Web3.keccak(text=f"{name}()")[:4])
    with pytest.raises(Exception) as caught:
        yield
    message = str(caught.value)
    assert selector.hex() in message or str(selector)[2:-1] in message, f"expected {name}, got: {message}"


def local_chain():
    """A fresh EVM with the registry deployed by account 0, which is also the registrar (the relayer)."""
    w3 = Web3(EthereumTesterProvider())
    keys = w3.provider.ethereum_tester.backend.account_keys
    owner, stranger = Account.from_key(keys[0].to_bytes()), Account.from_key(keys[1].to_bytes())
    return chainlib.deploy(w3, owner, network="local-evm"), stranger


def test_register_then_verify():
    chain, _ = local_chain()
    c = chainlib.commitment("ab" * 32, b"\x01" * 32)
    assert chain.verify(c) == (False, "0x" + "00" * 20, 0)
    reg = chain.register(c)
    ok, registrar, ts = chain.verify(c)
    assert ok and registrar == chain.account.address and ts == reg.block_time
    assert reg.tx_hash.startswith("0x") and reg.block >= 1


def test_refusals():
    chain, stranger = local_chain()
    c = chainlib.commitment("cd" * 32, b"\x02" * 32)
    chain.register(c)
    with reverts("AlreadyRegistered"):
        chain.register(c)
    with reverts("ZeroCommitment"):
        chain.register(bytes(32))

    as_stranger = chainlib.Chain(chain.w3, chain.contract, stranger, chain.network)
    with reverts("NotRegistrar"):
        as_stranger.register(chainlib.commitment("ef" * 32, b"\x03" * 32))
    with reverts("NotOwner"):
        as_stranger.send(chain.contract.functions.setRegistrar(stranger.address, True))


def test_owner_anchors_audit_roots():
    chain, _ = local_chain()
    root = Web3.keccak(text="audit log root")
    chain.send(chain.contract.functions.anchorRoot(root))
    assert chain.contract.functions.roots(root).call() > 0


def test_commitment_is_keccak_of_sha256_then_salt():
    sha, salt = "11" * 32, b"\x22" * 32
    assert chainlib.commitment(sha, salt) == Web3.keccak(bytes.fromhex(sha) + salt)
    assert chainlib.commitment(sha, salt) != chainlib.commitment(sha, b"\x23" * 32)


def test_committed_artifact_matches_the_solidity_source():
    import sys

    sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
    from compile_contract import ARTIFACT, compile_registry

    assert json.loads(ARTIFACT.read_text(encoding="utf-8")) == compile_registry(), "run scripts/compile_contract.py"


def test_register_signed_eip712_and_issuer_allowlist():
    chain, stranger = local_chain()
    lab_key = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
    lab_acct = Account.from_key(lab_key)
    c = chainlib.commitment("ab" * 32, b"\x04" * 32)
    issued_at = 1764300000

    sig = chainlib.sign_issuance(lab_key, chain.w3.eth.chain_id, chain.contract.address, c, issued_at)
    # Unlisted issuer is refused.
    with reverts("NotIssuer"):
        chain.register_signed(c, issued_at, sig)

    # Bad signature length is refused.
    with reverts("InvalidSignature"):
        chain.register_signed(c, issued_at, b"\x00" * 64)

    # Owner allowlists lab signing address; anyone can submit registerSigned with valid sig.
    chain.set_issuer(lab_acct.address, True)
    as_stranger = chainlib.Chain(chain.w3, chain.contract, stranger, chain.network)
    reg = as_stranger.register_signed(c, issued_at, sig)
    assert reg.block >= 1
    assert chain.verify(c)[0] is True
    assert chain.issuer_of(c) == (lab_acct.address, issued_at)
