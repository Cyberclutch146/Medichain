// Writes contracts/DocumentRegistry.json (ABI + bytecode), the one file the backend loads, so the API
// needs no Node toolchain. Run after editing the contract: `npm run export-artifact` (a test fails if stale).
import { writeFileSync } from "node:fs";
import { artifacts } from "hardhat";

const { contractName, abi, bytecode } = await artifacts.readArtifact("DocumentRegistry");
const out = new URL("../DocumentRegistry.json", import.meta.url);
writeFileSync(out, `${JSON.stringify({ contractName, solc: "0.8.24", abi, bytecode }, null, 2)}\n`, "utf-8");
console.log(`wrote ${out.pathname}`);
