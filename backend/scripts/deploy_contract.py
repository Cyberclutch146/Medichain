"""Deploy DocumentRegistry and allow the relayer to register commitments.

    CHAIN_RPC_URL=https://rpc-amoy.polygon.technology RELAYER_PRIVATE_KEY=0x... uv run python scripts/deploy_contract.py

The deployer becomes the owner and the first registrar. Put the printed address in .env as
REGISTRY_ADDRESS. Use a testnet-only key funded from a faucet; never a key holding real funds.
"""

import os
import sys
from pathlib import Path

from eth_account import Account
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.chain import deploy  # noqa: E402

rpc, key = os.environ.get("CHAIN_RPC_URL"), os.environ.get("RELAYER_PRIVATE_KEY")
if not (rpc and key):
    sys.exit("Set CHAIN_RPC_URL and RELAYER_PRIVATE_KEY")
w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 60}))
chain = deploy(w3, Account.from_key(key), network=os.environ.get("CHAIN_NETWORK", "polygon-amoy"))
print(f"REGISTRY_ADDRESS={chain.contract.address}")
