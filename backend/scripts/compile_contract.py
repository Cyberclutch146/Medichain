"""Compile contracts/DocumentRegistry.sol to contracts/DocumentRegistry.json (ABI + bytecode).
The API loads the JSON at runtime, so production needs no compiler. Run after editing the contract:

    uv run python scripts/compile_contract.py
"""

import json
from pathlib import Path

import solcx

SOLC = "0.8.24"
ROOT = Path(__file__).resolve().parents[2] / "contracts"
SOURCE, ARTIFACT = ROOT / "DocumentRegistry.sol", ROOT / "DocumentRegistry.json"


def compile_registry() -> dict:
    solcx.install_solc(SOLC)
    out = solcx.compile_source(
        SOURCE.read_text(encoding="utf-8"), output_values=["abi", "bin"], solc_version=SOLC, optimize=True, optimize_runs=200
    )
    contract = out["<stdin>:DocumentRegistry"]
    return {"contractName": "DocumentRegistry", "solc": SOLC, "abi": contract["abi"], "bytecode": "0x" + contract["bin"]}


if __name__ == "__main__":
    ARTIFACT.write_text(json.dumps(compile_registry(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {ARTIFACT}")
