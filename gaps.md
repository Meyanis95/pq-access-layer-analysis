# Gaps

One thing that has to exist and does not, specified well enough for its owner to build.

| Id | Title | Status |
|---|---|---|
| [G-1](#G-1) | Read the positions tied to an account's ECDSA key | missing |
| [G-2](#G-2) | Classify an account and pre-check a delegate | missing |
| [G-3](#G-3) | Frame transactions in the main libraries, at the devnet's format | in-progress |
| [G-4](#G-4) | Check a validation prefix against the public mempool rules | missing |
| [G-5](#G-5) | A Solidity library for the frame instructions | in-progress |
| [G-6](#G-6) | Sponsor the first transaction of an account that holds no ETH | missing |
| [G-7](#G-7) | A leanSPHINCS signer for wallets and devices | in-progress |
| [G-8](#G-8) | Node RPC for frame transactions | in-progress |
| [G-9](#G-9) | Compiler support for the new instructions | in-progress |
| [G-10](#G-10) | An index of which contracts have recovered an address with ecrecover | missing |
| [G-11](#G-11) | Find the contracts that store an address as signer, owner or operator | missing |
| [G-12](#G-12) | The class of a contract and its way out, by code hash, for a program to read | missing |
| [G-13](#G-13) | Simulate a call as the account would make it after migrating | missing |
| [G-14](#G-14) | A record of the signatures an account has given and that are still usable | missing |

### <a id="G-1"></a>G-1 Read the positions tied to an account's ECDSA key

`where: indexer` · `status: missing`

- **Blocks:** [W-2.1](requirements.md#W-2.1), [W-2.3](requirements.md#W-2.3)
- **Exists in:** partly: the pq-chain-analysis lookup answers per contract, not per account
- **Tracking:** none

**What is missing**

A wallet cannot ask: which contracts hold something for this account that only its ECDSA signature can release, and where is this address a signer? pq-chain-analysis classifies contracts; nothing joins that to one account's balances and roles.

**Proposed interface**

```ts
type Position = {
  chainId: number
  contract: Address
  kind: 'exit-needs-signature' | 'signer-role' | 'signed-shortcut'
  pattern: string            // pq-chain-analysis pattern id, e.g. 'PQ-16'
  upgradeable: boolean | null
  heldUsd: number | null
  alternative: string | null // e.g. 'approve', 'approveHash', null when none
}
getKeyBoundPositions(account: Address, chainId: number): Promise<Position[]>
```

**Pseudo-logic**

1. Load the contracts the account has balances, allowances or roles in (indexer: token balances, vault shares, multisig owner sets).
2. For each, look up its pq-chain-analysis findings by address or by code family.
3. Keep the findings whose pattern is triggered by this account migrating (PQ-16, PQ-17, PQ-19, PQ-20, PQ-21, PQ-26).
4. For signer roles, read the contract's owner or signer set and test membership.
5. Return one `Position` per match, with the alternative path the finding names.

A contract missing from the dataset is unknown, not safe; the function has to say so.

The pieces this join needs are gaps of their own: [G-10](#G-10) to [G-14](#G-14). The cases are listed in [exposure](paths/eoa-to-8141-via-7851/wallet-guide.md#lookups).

### <a id="G-2"></a>G-2 Classify an account and pre-check a delegate

`where: front-end-library` · `status: missing`

- **Blocks:** [W-1.1](requirements.md#W-1.1), [W-5.1](requirements.md#W-5.1)
- **Exists in:** none found; libraries test for the 0xef0100 prefix only
- **Tracking:** none

**What is missing**

Libraries have helpers for EIP-7702 delegations but none that returns the four classes of W-1.1 or that checks a delegate address against W-5.1.

**Proposed interface**

```ts
type Authority =
  | { class: 'plain' }
  | { class: 'ecdsa-delegated'; delegate: Address }
  | { class: 'ecdsa-disabled';  delegate: Address }
  | { class: 'contract' }
getAccountAuthority(client, account: Address): Promise<Authority>

type DelegateCheck = { ok: boolean; reason?: 'no-code' | 'is-delegation' | 'is-precompile' | 'is-self' }
checkDelegate(client, account: Address, delegate: Address): Promise<DelegateCheck>
```

**Pseudo-logic**

`getAccountAuthority`:
1. `code = eth_getCode(account, 'latest')`.
2. empty → `plain`.
3. 23 bytes and starts with `0xef0100` → `ecdsa-delegated`, delegate = last 20 bytes.
4. 23 bytes and starts with `0xef0101` → `ecdsa-disabled`, delegate = last 20 bytes.
5. otherwise → `contract`.

`checkDelegate`:
1. `delegate == account` → `is-self`.
2. delegate inside the precompile ranges → `is-precompile`.
3. `code = eth_getCode(delegate)`; empty → `no-code`.
4. 23 bytes starting with `0xef01` → `is-delegation`.
5. otherwise ok.

### <a id="G-3"></a>G-3 Frame transactions in the main libraries, at the devnet's format

`where: front-end-library` · `status: in-progress`

- **Blocks:** [T-6.1](requirements.md#T-6.1), [T-6.2](requirements.md#T-6.2), [T-6.3](requirements.md#T-6.3), [T-6.4](requirements.md#T-6.4)
- **Exists in:** viem (one pull request merged, one open), ox and alloy (open); two community kits on an older format
- **Tracking:** wevm/viem#5165 (open) and #5734 (merged 2026-12-12); wevm/ox#772 (open); alloy-rs/alloy#4646 (open); statuses read 2026-12-13

**What is missing**

No released version of viem, ox, alloy or ethers builds a type `0x06` transaction with proof frames as hegota-devnet-0 expects. Wallets cannot build on a stable API yet. Community libraries read on 2026-12-10 implemented the earlier signature-list format.

**Proposed interface**

```ts
encodeFrameTransaction(tx: FrameTransaction): Hex                 // 0x06 || rlp(payload)
computeSigHash(tx: FrameTransaction): Hex                         // proofs elided to [claim, length]
computeTxHash(tx: FrameTransaction): Hex                          // rlp([sigHash, witnessHash])
proofFrame(verifier: Address, key: Hex, proof: Hex, msg?: Hex): Frame
signFrameTransaction(tx, signers: ProofSigner[]): Promise<FrameTransaction>
decodeFrameReceipt(raw): { payer: Address; frames: FrameReceipt[]; status: 'success' | 'reverted' }
```

**Pseudo-logic**

`signFrameTransaction`:
1. For each signer, append a proof frame with its claim and a placeholder proof of the signer's fixed length (5,682 bytes for leanSPHINCS, 65 for secp256k1).
2. Check the static constraints of T-6.1.
3. Compute the signature hash (T-6.2). It depends on the proof lengths only.
4. Ask each signer to sign it; replace the placeholders.
5. Return the transaction; `computeTxHash` gives its identifier (T-6.3).

Test: reproduce `transaction_hash_vectors.json` of the pinned test release.

### <a id="G-4"></a>G-4 Check a validation prefix against the public mempool rules

`where: node-rpc` · `status: missing`

- **Blocks:** [C-5.4](requirements.md#C-5.4), [W-6.3](requirements.md#W-6.3)
- **Exists in:** none found
- **Tracking:** none

**What is missing**

The rules of EIP-8141's Mempool section are enforced inside each node. A wallet team has no way to ask whether its validation code passes them, short of submitting to a node and reading an error string.

**Proposed interface**

```ts
type Violation = { rule: 'prefix-shape' | 'verify-gas' | 'state-gas' | 'banned-opcode' | 'foreign-storage'
                       | 'state-write' | 'delegated-callee' | 'missing-approve'; frame: number; detail: string }
checkValidationPrefix(client, tx: FrameTransaction): Promise<{ ok: boolean; gasUsed: bigint; violations: Violation[] }>
```
A node method with the same result (for example `debug_validateFrameTransaction`) would serve every library.

**Pseudo-logic**

1. Split the frames into validation prefix and execution body: the prefix ends with the first frame after which `payer` is set.
2. Match the prefix against the four recognised shapes, after any proof frames.
3. Sum `limits.execution` and `limits.state` over the prefix; compare with 100,000 and 500,000.
4. Evaluate protocol-verifier proof frames natively.
5. Trace the remaining prefix frames on current state. Flag each banned opcode, each `SLOAD` outside `tx.sender`, each state write, each `CALL*` or `EXTCODE*` to an address without code or with a delegation.
6. Check that each `VERIFY` frame of the prefix ends in the `APPROVE` its flags require.

### <a id="G-5"></a>G-5 A Solidity library for the frame instructions

`where: contract-library` · `status: in-progress`

- **Blocks:** [C-5.1](requirements.md#C-5.1), [C-5.2](requirements.md#C-5.2)
- **Exists in:** draft compiler branches for classic Solidity, Fe and Core Solidity, with example contracts in argotorg/pq-contracts; we deployed that repository's published account and migrator bytecode and ran them (results, K1 to K5), and did not build the compilers; the built-in members of the classic Solidity draft (`tx.hasclaim`, `tx.approve`) stand in for a library
- **Tracking:** argotorg/solidity#17416, argotorg/fe#2141 and argotorg/solcore-rs#216, all drafts; read 2026-12-16

**What is missing**

A delegate has to read frame data, test claims and approve. Solidity has no built-ins for `TXPARAM`, `FRAMEPARAM`, `FRAMEDATACOPY`, `HASCLAIM` and `APPROVE`, so every wallet writes the same inline assembly.

**Proposed interface**

```solidity
library Frame {
    function count() internal view returns (uint256);
    function mode(uint256 i) internal view returns (uint256);
    function target(uint256 i) internal view returns (address);
    function data(uint256 i) internal view returns (bytes memory);
    function sigHash() internal view returns (bytes32);
    function hasClaim(address verifier, bytes32 key, bytes32 message) internal view returns (bool);
    function allowedScope() internal view returns (uint256);
    function approve(uint256 scope) internal;
}
```

**Pseudo-logic**

Each function is one instruction: `count` is `TXPARAM(0x09)`, `sigHash` is `TXPARAM(0x08)`, `hasClaim` is `HASCLAIM(verifier, key, message)`, `approve` is `APPROVE(0, 0, scope)`. All functions are `internal`, so the instructions compile into the calling contract: `APPROVE` acts on the account whose code runs it.

Depends on G-9. A worked example of these instructions in Yul is `assets/eip-8141/CanonicalPaymasterPay.yul` in ethereum/EIPs.

### <a id="G-6"></a>G-6 Sponsor the first transaction of an account that holds no ETH

`where: infrastructure` · `status: missing`

- **Blocks:** [W-6.2](requirements.md#W-6.2), [W-7.2](requirements.md#W-7.2)
- **Exists in:** none found: the EIP specifies a canonical paymaster contract; no operated instance or service was found
- **Tracking:** none

**What is missing**

EIP-8141 lets another account pay (`only_verify` then `pay`). For a user with tokens but no ETH to migrate, someone has to run a paymaster the public mempool accepts. A non-canonical paymaster may back one pending transaction at a time, so a service needs the canonical one, whose only authorization is a secp256k1 signature of its owner.

**Proposed interface**

No function signature can be proposed yet: what is missing is an operated service and its terms, not an API. Once one exists, a wallet needs: `getPaymasterFrame(tx): Promise<Frame>`, returning the `pay` frame and the proof frame of the paymaster's owner over the transaction's signature hash.

**Pseudo-logic**

1. Wallet builds the migration transaction with an `only_verify` frame for the sender.
2. Wallet sends the unsigned transaction to the sponsor.
3. Sponsor checks its policy, signs the signature hash with the paymaster owner's key, returns the proof frame and the `pay` frame targeting its canonical paymaster instance.
4. Nodes reserve `max_fee` against the paymaster's balance until inclusion.

Open: the canonical paymaster's own authorization is secp256k1 only.

### <a id="G-7"></a>G-7 A leanSPHINCS signer for wallets and devices

`where: signer-library` · `status: in-progress`

- **Blocks:** [H-4.1](requirements.md#H-4.1), [W-4.1](requirements.md#W-4.1), [W-4.2](requirements.md#W-4.2)
- **Exists in:** reference Python signer in ethereum/lean-sphincs; community implementations in Rust and C# (not reviewed)
- **Tracking:** ethereum/lean-sphincs (under audit)

**What is missing**

Wallets need key generation and signing in the languages they ship (TypeScript, Swift, Kotlin, embedded C or Rust), with the signature count built in. The reference signer is Python. The scheme is under audit and may still change.

**Proposed interface**

```ts
generateKey(profile: 'standard' | 'automated', seed?: Bytes32): { secretSeed: Bytes32; publicKey: Bytes36 }
claimKey(publicKey: Bytes36): Bytes32                       // keccak256(publicKey)
sign(secretSeed: Bytes32, msg32: Bytes32, counter: Counter): Promise<Bytes5646>
```

**Pseudo-logic**

`sign`:
1. `counter.increment()`; refuse when the profile's limit is reached.
2. `message = msg32 || 0x00000000` (36 bytes).
3. Return the 5,646-byte signature of the specification's `sign`.

`Counter` is storage the wallet provides, shared by every device that holds the key.

### <a id="G-8"></a>G-8 Node RPC for frame transactions

`where: node-rpc` · `status: in-progress`

- **Blocks:** [T-6.4](requirements.md#T-6.4), [T-6.5](requirements.md#T-6.5)
- **Exists in:** client devnet branches
- **Tracking:** ethereum/execution-apis#907 (open, read 2026-12-13)

**What is missing**

The JSON-RPC definitions for frame transactions and their receipts are still a pull request. One community library reported on 2026-12-10 that nodes cannot estimate execution and state gas per frame, so the caller sets every limit by hand.

**Proposed interface**

```
eth_getTransactionReceipt  → adds payer, frameReceipts[{ status, gasUsed: { execution, state }, logs }]
eth_estimateFrameGas(tx)   → [{ execution, state }, ...]   // one entry per frame; name is a proposal
```

**Pseudo-logic**

`eth_estimateFrameGas`:
1. Evaluate the proof frames; their execution gas is the verifier's fixed cost.
2. Execute each remaining frame in order on pending state with an unbounded limit, recording execution and state gas separately.
3. Return one pair per frame, with a margin left to the caller.

### <a id="G-9"></a>G-9 Compiler support for the new instructions

`where: compiler` · `status: in-progress`

- **Blocks:** [C-5.1](requirements.md#C-5.1), [C-5.7](requirements.md#C-5.7)
- **Exists in:** draft compiler branches for classic Solidity, Fe and Core Solidity, with example contracts in argotorg/pq-contracts; we deployed that repository's published account and migrator bytecode and ran them (results, K1 to K5), and did not build the compilers
- **Tracking:** argotorg/solidity#17416, argotorg/fe#2141 and argotorg/solcore-rs#216, all drafts; read 2026-12-16

**What is missing**

Released Solidity and Vyper compilers do not know `APPROVE`, `TXPARAM`, `FRAMEPARAM`, `FRAMEDATACOPY`, `HASCLAIM` or `SETSELFDELEGATE`. A delegate is written with raw opcodes through `verbatim` or with a patched compiler.

**Proposed interface**

An EVM version target in solc and Vyper that enables these instructions in inline assembly, for example `--evm-version` with the Hegotá fork name once it is fixed.

**Pseudo-logic**

No logic of its own: each instruction maps to one opcode (`APPROVE` 0xaa, `TXPARAM` 0xb0, `FRAMEDATALOAD` 0xb1, `FRAMEDATACOPY` 0xb2, `FRAMEPARAM` 0xb3, `HASCLAIM` 0xb4, `SETSELFDELEGATE` 0xA7 provisional).

### <a id="G-10"></a>G-10 An index of which contracts have recovered an address with ecrecover

`where: indexer` · `status: missing`

- **Blocks:** [W-2.1](requirements.md#W-2.1), [W-2.3](requirements.md#W-2.3)
- **Exists in:** partly: pq-chain-analysis traced every call to the precompile over 100,000 blocks for its study; the result is per contract and not published per recovered address
- **Tracking:** none

**What is missing**

The direct evidence that a contract relies on an account's ECDSA key is that it called `ecrecover` and got that account's address back. No public index answers "which contracts have recovered this address, and in which function". It needs traces of the whole history, which a wallet cannot produce from an ordinary RPC endpoint.

**Proposed interface**

```ts
type Recovery = { contract: Address; codeHash: Hex; selector: Hex; lastBlock: number; count: number }
getRecoveries(recovered: Address, chainId: number): Promise<Recovery[]>
```

**Pseudo-logic**

1. Trace every transaction; keep each call to address `0x01` with its output and the contract and function that made it.
2. Key the rows by the recovered address.
3. Serve them by address prefix, so that a wallet can ask without naming one account.

It finds only what has already happened: a signer role that was never used is not in it ([G-11](#G-11)).

### <a id="G-11"></a>G-11 Find the contracts that store an address as signer, owner or operator

`where: indexer` · `status: missing`

- **Blocks:** [W-2.3](requirements.md#W-2.3)
- **Exists in:** partly: the Safe transaction service lists the Safes of an owner (not read by us); nothing found for other wallets or for signer roles in applications
- **Tracking:** none

**What is missing**

An account can be a signer of a multisig or the trusted key of a service without ever having signed for it. That role lives in the contract's storage, or in its code as an immutable. No RPC method answers "which contracts hold this address". The wallets that lock ([stakes](paths/eoa-to-8141-via-7851/results.md#stakes), rows 6 and 6b) are found only this way.

**Proposed interface**

```ts
type Role = { contract: Address; codeHash: Hex; where: 'storage' | 'code'; slot: Hex | null }
getRoles(holder: Address, chainId: number): Promise<Role[]>
```

**Pseudo-logic**

1. Walk the state: every storage value whose low 20 bytes are an address that has sent a transaction, keyed by that address.
2. Scan every runtime code for the same 20 bytes (immutables and constants).
3. Keep the contracts whose code calls `ecrecover` ([G-12](#G-12) gives the class).
4. Serve by address prefix.

A value that looks like an address is not always a role; the class of the contract decides.

### <a id="G-12"></a>G-12 The class of a contract and its way out, by code hash, for a program to read

`where: infrastructure` · `status: missing`

- **Blocks:** [W-2.1](requirements.md#W-2.1), [W-3.5](requirements.md#W-3.5)
- **Exists in:** partly: pq-chain-analysis publishes one card per contract and issue (pattern, impact, an action in words) and a lookup by address; mainnet only, and a contract not in it is not cleared
- **Tracking:** none

**What is missing**

A wallet needs, for a contract the account is tied to: which pattern applies, whether a direct call does the same act, whether the contract asks through ERC-1271 and with how many bytes, and the call that gets the user out. The registry holds this as text for a reader. Nothing gives it as data, by code hash, for other chains, with the call to make.

**Proposed interface**

```ts
type ContractClass = {
  codeHash: Hex
  pattern: string                      // 'PQ-16', 'PQ-17', 'PQ-19', 'PQ-20', 'PQ-21', 'PQ-26', ...
  erc1271: 'none' | 'bytes32' | 'bytes' | '65-bytes-only'
  directCall: string | null            // the function that does the same act without a signature
  exit: { fn: string; who: 'holder' | 'co-signers' | 'admin' } | null
  read: 'source' | 'bytecode' | 'not-read'
}
getClass(codeHash: Hex, chainId: number): Promise<ContractClass | null>   // null: unknown, not safe
```

**Pseudo-logic**

1. Take the registry's cards; add the fields above from each card's checks.
2. Key by runtime code hash, so that a copy on another chain gets the same class.
3. Publish as files a wallet can download or query by prefix.
4. Return `null` for a code hash nobody classified, and have the wallet say "not checked".

### <a id="G-13"></a>G-13 Simulate a call as the account would make it after migrating

`where: node-rpc` · `status: missing`

- **Blocks:** [W-2.1](requirements.md#W-2.1)
- **Exists in:** partly: `eth_call` with a state override in some clients; the RPC node of hegota-devnet-0 did not apply an override in our run, and no mainnet endpoint runs EIP-8151
- **Tracking:** none

**What is missing**

The surest check of one position is to run the exit with code at the account and see whether it reverts. That needs a node with today's mainnet state and the fork's rules (EIP-8151 `ecrecover`, the `0xef0101` indicator), and a way to give the account its future code for one call. The registry's study does this with its own engine; no wallet can.

**Proposed interface**

```ts
simulateAsMigrated(account: Address, delegate: Address, call: { to: Address; data: Hex; value?: bigint }, chainId: number)
  : Promise<{ ok: boolean; revert: string | null; gasUsed: bigint }>
```

**Pseudo-logic**

1. Fork the chain's latest state.
2. Set the account's code to `0xef0101 || delegate`.
3. Run the call under the fork's rules, from the account.
4. Return the result, and the same call without step 2 for comparison.

### <a id="G-14"></a>G-14 A record of the signatures an account has given and that are still usable

`where: wallet-sdk` · `status: missing`

- **Blocks:** [W-2.4](requirements.md#W-2.4)
- **Exists in:** none found: order books and relayers each list their own; nothing joins them and nothing is kept by wallets in a common form
- **Tracking:** none

**What is missing**

A permit, an order or a voucher signed off chain leaves no trace on chain until it is used. After migration it is void ([stakes](paths/eoa-to-8141-via-7851/results.md#stakes), row 4), and where another party relied on it that party loses (PQ-15). Only the wallet saw the signature being made.

**Proposed interface**

```ts
type Given = { chainId: number; verifyingContract: Address; primaryType: string; digest: Hex; deadline: number | null; signedAt: number }
listOutstanding(account: Address): Promise<Given[]>
```

**Pseudo-logic**

1. On every `eth_signTypedData_v4` and `personal_sign`, store the domain, the type, the digest and any deadline.
2. Drop an entry when its deadline passes or its nonce is used on chain.
3. Before migration, list what is left.

It cannot know signatures made in another wallet with the same key.
