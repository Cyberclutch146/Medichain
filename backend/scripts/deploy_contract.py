"""Deploy DocumentRegistry with a cold owner key and allow one relayer address to write.

    CHAIN_RPC_URL=https://rpc-amoy.polygon.technology CHAIN_ID=80002 \
    OWNER_PRIVATE_KEY=0x... RELAYER_ADDRESS=0x... uv run python scripts/deploy_contract.py

The owner only adds and removes registrars: keep its key off the API's server, which holds just the
relayer's. The two must differ. Put the printed lines in .env. Use testnet-only keys funded from a
faucet (the owner pays for the deployment, the relayer for writes); never a key holding real funds.

    uv run python scripts/deploy_contract.py --local

Deploys to a local Hardhat node (`npm run node` in contracts/) with its public test accounts: #0
owns, #1 relays. `med` runs this for you.
"""

import os
import sys
from pathlib import Path

from eth_account import Account

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core import chain as chainlib  # noqa: E402

LOCAL_RPC = "http://127.0.0.1:8545"


def main() -> None:
    local = "--local" in sys.argv[1:]
    if local:
        rpc, chain_id = LOCAL_RPC, chainlib.HARDHAT_CHAIN_ID
        owner, relayer = chainlib.hardhat_account(0), chainlib.hardhat_account(1).address
    else:
        rpc, owner_key, relayer = (os.environ.get(k) for k in ("CHAIN_RPC_URL", "OWNER_PRIVATE_KEY", "RELAYER_ADDRESS"))
        if not (rpc and owner_key and relayer):
            sys.exit("Set CHAIN_RPC_URL, OWNER_PRIVATE_KEY and RELAYER_ADDRESS (or pass --local)")
        chain_id, owner = int(os.environ.get("CHAIN_ID", chainlib.AMOY_CHAIN_ID)), Account.from_key(owner_key)

    gate = chainlib.RpcGate(per_minute=60)
    w3 = chainlib.connect(chainlib.http_provider(rpc), gate)
    max_fee_wei = int(float(os.environ.get("MAX_FEE_GWEI", 200)) * 10**9)
    try:
        address = chainlib.deploy(w3, owner, relayer, chain_id=chain_id, gate=gate, max_fee_wei=max_fee_wei)
    except chainlib.ChainConfigError as e:
        sys.exit(str(e))

    if local:  # the relayer key printed here is Hardhat's public test key
        print(f"CHAIN_RPC_URL={rpc}")
        print(f"RELAYER_PRIVATE_KEY={chainlib.hardhat_account(1).key.to_0x_hex()}")
    print(f"CHAIN_ID={chain_id}")
    print(f"REGISTRY_ADDRESS={address}")


if __name__ == "__main__":
    main()
