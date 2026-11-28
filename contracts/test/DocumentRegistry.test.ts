import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import { artifacts, network } from "hardhat";
import { concatHex, type Hex, keccak256, parseEventLogs, toHex, zeroAddress, zeroHash } from "viem";

const { viem, provider } = await network.create();
const client = await viem.getPublicClient();
const testClient = await viem.getTestClient();
const [owner, relayer, stranger] = await viem.getWalletClients();

const readJson = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf-8"));

interface Vector {
  name: string;
  kind: number;
  payloads: Hex[];
  leaves: Hex[];
  root: Hex;
  proofs: Hex[][];
}
const vectors: Vector[] = readJson("./merkle-vectors.json").vectors;

/** Deployed by the owner, with only the relayer allowed to write: the owner is not a registrar. */
async function deploy() {
  const registry = await viem.deployContract("DocumentRegistry");
  await registry.write.setRegistrar([relayer.account.address, true]);
  const as = (wallet: typeof relayer) => ({ account: wallet.account });
  return { registry, as };
}

const sameAddress = (a: string, b: string) => assert.equal(a.toLowerCase(), b.toLowerCase());
const timeOf = async (hash: Hex) => {
  const receipt = await client.waitForTransactionReceipt({ hash });
  return { receipt, timestamp: (await client.getBlock({ blockNumber: receipt.blockNumber })).timestamp };
};

const ROOT = keccak256(toHex("batch root"));
const COMMITMENT = keccak256(toHex("commitment"));

describe("anchorRoot", () => {
  it("lets a registrar anchor a root and records the block time", async () => {
    const { registry, as } = await deploy();
    assert.equal(await registry.read.roots([ROOT]), 0n);
    const { receipt, timestamp } = await timeOf(await registry.write.anchorRoot([ROOT], as(relayer)));
    assert.equal(await registry.read.roots([ROOT]), timestamp);

    const [event, ...rest] = parseEventLogs({ abi: registry.abi, logs: receipt.logs, eventName: "RootAnchored" });
    assert.equal(rest.length, 0);
    assert.equal(event.args.root, ROOT);
    sameAddress(event.args.registrar, relayer.account.address);
    assert.equal(event.args.timestamp, timestamp);
  });

  it("refuses the owner who is not a registrar, and a stranger", async () => {
    const { registry, as } = await deploy();
    for (const wallet of [owner, stranger]) {
      await viem.assertions.revertWithCustomError(registry.write.anchorRoot([ROOT], as(wallet)), registry, "NotRegistrar");
    }
  });

  it("refuses the zero root", async () => {
    const { registry, as } = await deploy();
    await viem.assertions.revertWithCustomError(registry.write.anchorRoot([zeroHash], as(relayer)), registry, "ZeroRoot");
  });

  it("writes a root once: a second attempt reverts and the first timestamp survives", async () => {
    const { registry, as } = await deploy();
    const { timestamp: first } = await timeOf(await registry.write.anchorRoot([ROOT], as(relayer)));
    await testClient.increaseTime({ seconds: 100 });
    await testClient.mine({ blocks: 1 });
    await viem.assertions.revertWithCustomError(registry.write.anchorRoot([ROOT], as(relayer)), registry, "AlreadyAnchored");
    assert.equal(await registry.read.roots([ROOT]), first);
  });

  it("stops when the owner removes the relayer (the emergency stop)", async () => {
    const { registry, as } = await deploy();
    await registry.write.setRegistrar([relayer.account.address, false]);
    await viem.assertions.revertWithCustomError(registry.write.anchorRoot([ROOT], as(relayer)), registry, "NotRegistrar");
    await viem.assertions.revertWithCustomError(registry.write.register([COMMITMENT], as(relayer)), registry, "NotRegistrar");
  });
});

describe("register and verify (as v1)", () => {
  it("registers a commitment once and reports who and when", async () => {
    const { registry, as } = await deploy();
    assert.deepEqual(await registry.read.verify([COMMITMENT]), [false, zeroAddress, 0n]);
    const { receipt, timestamp } = await timeOf(await registry.write.register([COMMITMENT], as(relayer)));
    const [registered, registrar, at] = await registry.read.verify([COMMITMENT]);
    assert.equal(registered, true);
    sameAddress(registrar, relayer.account.address);
    assert.equal(at, timestamp);

    const [event] = parseEventLogs({ abi: registry.abi, logs: receipt.logs, eventName: "Registered" });
    assert.equal(event.args.commitment, COMMITMENT);
    assert.equal(event.args.timestamp, timestamp);

    await viem.assertions.revertWithCustomError(registry.write.register([COMMITMENT], as(relayer)), registry, "AlreadyRegistered");
  });

  it("refuses a zero commitment and a stranger", async () => {
    const { registry, as } = await deploy();
    await viem.assertions.revertWithCustomError(registry.write.register([zeroHash], as(relayer)), registry, "ZeroCommitment");
    await viem.assertions.revertWithCustomError(registry.write.register([COMMITMENT], as(stranger)), registry, "NotRegistrar");
  });

  it("lets only the owner set registrars", async () => {
    const { registry, as } = await deploy();
    sameAddress(await registry.read.owner(), owner.account.address);
    await viem.assertions.revertWithCustomError(
      registry.write.setRegistrar([stranger.account.address, true], as(relayer)),
      registry,
      "NotOwner",
    );
  });
});

describe("verifyInclusion (Plan 06 §5.1)", () => {
  const flip = (h: Hex): Hex => `${h.slice(0, -1)}${h.endsWith("0") ? "1" : "0"}` as Hex;

  for (const v of vectors) {
    it(`accepts every proof and rejects tampered ones: ${v.name}`, async () => {
      const { registry } = await deploy();
      const leaves = v.payloads.map((p) => keccak256(concatHex(["0x00", toHex(v.kind, { size: 1 }), p])));
      assert.deepEqual([...new Set(leaves)].sort(), v.leaves);

      for (const [i, leaf] of v.leaves.entries()) {
        const proof = v.proofs[i];
        const check = (l: Hex, p: Hex[], r: Hex) => registry.read.verifyInclusion([l, p, r]);
        assert.equal(await check(leaf, proof, v.root), true);
        assert.equal(await check(flip(leaf), proof, v.root), false);
        assert.equal(await check(leaf, proof, flip(v.root)), false);
        assert.equal(await check(leaf, [...proof, zeroHash], v.root), false);
        for (const [j, sibling] of proof.entries()) {
          assert.equal(await check(leaf, proof.with(j, flip(sibling)), v.root), false);
        }
      }
    });
  }
});

describe("exported artifact", () => {
  it("DocumentRegistry.json matches the compiled contract (else: npm run export-artifact)", async () => {
    const { abi, bytecode } = await artifacts.readArtifact("DocumentRegistry");
    assert.deepEqual(readJson("../DocumentRegistry.json"), { contractName: "DocumentRegistry", solc: "0.8.24", abi, bytecode });
  });
});
