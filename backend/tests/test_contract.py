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


def test_registrar_anchors_a_root():
    chain, _ = local_chain()  # deploy() makes the deploying account a registrar
    root = Web3.keccak(text="batch root")
    chain.send(chain.contract.functions.anchorRoot(root))
    assert chain.contract.functions.roots(root).call() > 0


def test_commitment_is_keccak_of_sha256_then_salt():
    sha, salt = "11" * 32, b"\x22" * 32
    assert chainlib.commitment(sha, salt) == Web3.keccak(bytes.fromhex(sha) + salt)
    assert chainlib.commitment(sha, salt) != chainlib.commitment(sha, b"\x23" * 32)
