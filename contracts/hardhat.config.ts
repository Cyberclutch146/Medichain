import hardhatNodeTestRunner from "@nomicfoundation/hardhat-node-test-runner";
import hardhatViem from "@nomicfoundation/hardhat-viem";
import hardhatViemAssertions from "@nomicfoundation/hardhat-viem-assertions";
import { defineConfig } from "hardhat/config";

export default defineConfig({
  plugins: [hardhatViem, hardhatViemAssertions, hardhatNodeTestRunner],
  paths: { sources: "src" },
  solidity: { version: "0.8.24", settings: { optimizer: { enabled: true, runs: 200 } } },
  networks: {
    // The local node (`npm run node`): a block every 2 s, as on Amoy. Tests use the automining default.
    localPolygon: { type: "edr-simulated", chainId: 31337, mining: { auto: false, interval: 2000 } },
  },
});
