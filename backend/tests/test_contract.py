"""The backend's client against the exported DocumentRegistry artifact, on an in-process EVM (py-evm).
The contract's own tests are in contracts/test/ (Hardhat)."""

from contextlib import contextmanager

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


def client_for(chain, account):
    """The same registry, signed for by another account."""
    return chainlib.chain_at(
        chain.w3, chain.contract.address, account, network=chain.network, chain_id=chain.chain_id, gate=chain.gate, block_time_s=chain.block_time_s
    )


def local_chain():
    """A fresh EVM: account 0 deploys and owns the registry, account 1 (the relayer) is its only registrar."""
    gate = chainlib.RpcGate()
    w3 = chainlib.connect(EthereumTesterProvider(), gate)
    owner, relayer, stranger = (Account.from_key(k.to_bytes()) for k in w3.provider.ethereum_tester.backend.account_keys[:3])
    chain_id = w3.eth.chain_id
    address = chainlib.deploy(w3, owner, relayer.address, chain_id=chain_id, gate=gate, block_time_s=0)
    chain = chainlib.chain_at(w3, address, relayer, network="local-evm", chain_id=chain_id, gate=gate, block_time_s=0)
    return chain, owner, stranger


def test_register_then_verify():
    chain, *_ = local_chain()
    c = chainlib.commitment("ab" * 32, b"\x01" * 32)
    assert chain.verify(c) == (False, "0x" + "00" * 20, 0)
    reg = chain.register(c)
    ok, registrar, ts = chain.verify(c)
    assert ok and registrar == chain.account.address and ts == reg.block_time
    assert reg.tx_hash.startswith("0x") and reg.block >= 1


def test_refusals():
    chain, owner, stranger = local_chain()
    c = chainlib.commitment("cd" * 32, b"\x02" * 32)
    chain.register(c)
    with reverts("AlreadyRegistered"):
        chain.register(c)
    with reverts("ZeroCommitment"):
        chain.register(bytes(32))

    other = chainlib.commitment("ef" * 32, b"\x03" * 32)
    for account in (owner, stranger):  # the owner only sets registrars; it can't write
        with reverts("NotRegistrar"):
            client_for(chain, account).register(other)
    with reverts("NotOwner"):
        client_for(chain, stranger).send(chain.contract.address, chain.contract.encode_abi("setRegistrar", args=[stranger.address, True]))


def test_registrar_anchors_a_root_once():
    chain, *_ = local_chain()
    root = bytes(Web3.keccak(text="batch root"))
    anchored = chain.anchor_root(root)
    assert chain.contract.functions.roots(root).call() == anchored.block_time
    with reverts("AlreadyAnchored"):
        chain.anchor_root(root)


def test_a_gas_limit_that_is_too_low_is_estimated_once_and_remembered():
    chain, *_ = local_chain()
    chain.gas_limit = 30_000  # a register needs about 48,500
    chain.gate.calls.clear()
    chain.register(b"\x07" * 32)
    assert chain.gas_limit > 48_000 and chain.gate.calls["eth_estimateGas"] == 1
    chain.register(b"\x08" * 32)
    assert chain.gate.calls["eth_estimateGas"] == 1


def test_commitment_is_keccak_of_sha256_then_salt():
    sha, salt = "11" * 32, b"\x22" * 32
    assert chainlib.commitment(sha, salt) == Web3.keccak(bytes.fromhex(sha) + salt)
    assert chainlib.commitment(sha, salt) != chainlib.commitment(sha, b"\x23" * 32)


def test_register_signed_eip712_and_issuer_allowlist():
    chain, owner, stranger = local_chain()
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
    with reverts("NotOwner"):
        chain.set_issuer(lab_acct.address, True)
    client_for(chain, owner).set_issuer(lab_acct.address, True)
    as_stranger = client_for(chain, stranger)
    reg = as_stranger.register_signed(c, issued_at, sig)
    assert reg.block >= 1
    assert chain.verify(c)[0] is True
    assert chain.issuer_of(c) == (lab_acct.address, issued_at)
