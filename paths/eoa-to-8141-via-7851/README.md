# Path: an existing account becomes a frame-transaction wallet and retires its ECDSA key

Path id: `eoa-to-8141-via-7851`

The account keeps its address. It ends up running wallet code that checks a post-quantum key, and its ECDSA key is retired.

## Words used here

- Delegate: the contract whose code an account runs after pointing at it.
- Delegation indicator: the 23 bytes an account holds as code to point at its delegate: `0xef0100 || address` (ECDSA still active) or `0xef0101 || address` (ECDSA retired).
- Frame: one call inside a frame transaction.
- Proof frame: a frame carrying a signature for the protocol to verify before anything else runs.
- Claim: what a verified proof frame establishes: this verifier accepted this key for this message.
- Validation prefix: the frames up to the one that approves payment.
- Migrated account: an account whose code is `0xef0101 || delegate`.

## What the protocol provides

| EIP | What it does on this path |
|---|---|
| EIP-8141 | The frame transaction (type `0x06`), the leanSPHINCS verifier, and a set-delegate operation for accounts without code |
| EIP-7851 | Code `0xef0101 || delegate`: the ECDSA key can no longer send transactions or sign EIP-7702 authorizations |
| EIP-8151 | `ecRecover` returns nothing for an account with that code, so contracts stop accepting the key's signatures |

One write retires the key for both uses: once the account's code is `0xef0101 || delegate`, EIP-7851 and EIP-8151 both apply.

## At the fork, for every wallet and app

Three requirements apply from activation day, whether or not anyone migrates through your product:

- [W-1.1](../../requirements/W-1.1.md): recognise a migrated account (`0xef0101`). Other wallets will create them.
- [W-1.2](../../requirements/W-1.2.md): do not sign with the ECDSA key for such an account.
- [A-8.2](../../requirements/A-8.2.md): `ecrecover` costs more for every account, so fixed gas amounts fail.

Everything else on this page only matters once a user migrates.

## Two variants

| | Variant A, staged | Variant B, single transaction |
|---|---|---|
| Starting state | The account holds, or first installs, an EIP-7702 delegation (`0xef0100`) | The account has no code |
| How the key is retired | The wallet's code executes `SETSELFDELEGATE` | The default code's set-delegate operation, in a frame transaction |
| Reversible until | The `SETSELFDELEGATE` call | The transaction is included |
| New key proven | By an earlier transaction signed with it | Inside the same transaction, in an atomic batch |

Requirements that apply to one variant only say so.

## State of the account along the path

| After step | Variant A | Variant B |
|---|---|---|
| 1 to 4 | `0xef0100 || old delegate`, or empty | empty |
| 5 | `0xef0100 || new delegate`; ECDSA key still in full control | empty |
| 6 | same; one transaction signed by the new key is on chain | empty |
| 7 | `0xef0101 || new delegate` | `0xef0101 || new delegate` |

In variant B, steps 5 to 7 happen in one transaction. Its frames are in [W-6.2](../../requirements/W-6.2.md), taken from the EIP.

### Variant A, transaction by transaction

The EIPs give no sequence for variant A. This one is our proposal, and its second transaction rests on an open question ([Q-13](../../open-questions/Q-13.md)).

| # | Transaction | Signed by | What it does | Account code after |
|---|---|---|---|---|
| 1 | Type 4 (EIP-7702) | ECDSA key | Installs the delegation to the new delegate ([W-5.2](../../requirements/W-5.2.md)) | `0xef0100 || delegate` |
| 2 | Frame transaction | ECDSA key and new key, one proof frame each | The delegate, which holds no key yet, approves on the secp256k1 claim for the account; a `SENDER` frame runs the setup, which tests the leanSPHINCS claim and stores the key ([C-5.2](../../requirements/C-5.2.md)) | unchanged |
| 3 | Frame transaction | New key only | Any action. Shows the new key works ([W-6.1](../../requirements/W-6.1.md)) | unchanged |
| 4 | Frame transaction | New key only | A `SENDER` frame calls the delegate function that executes `SETSELFDELEGATE` ([W-7.1](../../requirements/W-7.1.md)) | `0xef0101 || delegate` |

- An account already delegated to the wallet's earlier delegate starts at transaction 1 with the new delegate's address. The new delegate must not rely on storage the earlier one left ([C-5.2](../../requirements/C-5.2.md)).
- After transaction 2 the delegate must stop accepting the ECDSA key ([C-5.5](../../requirements/C-5.5.md)).
- Until transaction 4 the ECDSA key can still replace the delegation with a new EIP-7702 authorization.

## Constants used on this path

From EIP-8141 and EIP-7851 at the commits listed in [PM.md](../../PM.md). Verifier addresses and the `SETSELFDELEGATE` opcode are provisional.

| Name | Value |
|---|---|
| Transaction type | `0x06` |
| Frame modes | `DEFAULT` 0, `VERIFY` 1, `SENDER` 2, `PROOF` 3 |
| Frame flags, bits 0-1 | Approval scope: `APPROVE_PAYMENT` `0x1`, `APPROVE_EXECUTION` `0x2`, both `0x3` |
| Frame flags, bit 2 | `ATOMIC_BATCH_FLAG` `0x4` |
| `SECP256K1_VERIFIER` | `0x81a1`; proof is `v || r || s` (65 bytes), `v` 0 or 1, low `s`; 3,000 gas; frame limit 3,100 |
| `LEANSPHINCS_VERIFIER` | `0x81a3`; proof is `pk || signature` (5,682 bytes); 21,200 gas; frame limit 21,300 |
| `SET_DELEGATE_SELECTOR` | `0xca5eb5e1` |
| `APPROVE` | opcode `0xaa`; stack `offset, length, scope` |
| `TXPARAM`, `FRAMEDATALOAD`, `FRAMEDATACOPY`, `FRAMEPARAM`, `HASCLAIM` | opcodes `0xb0` to `0xb4`; `TXPARAM(0x08)` is the signature hash |
| `SETSELFDELEGATE` | opcode `0xA7`; 100 gas, plus 9,000 when the indicator changes |
| Limits | 64 frames per transaction; 100,000 gas and 500,000 state gas for the validation prefix in the public mempool |

## Not covered yet

Known holes in this draft. Each needs requirements of its own.

- **An ECDSA key held on a hardware signer.** In variant B the old key signs the signature hash of a frame transaction (frame 0 of W-6.2). What the device shows and signs is not written.
- **The new key on a software wallet when the old one was on hardware.** The account ends up less protected than before; no risk covers it.
- **Replacing the post-quantum key.** W-4.2 asks for it before the signature limit; no contract requirement says how.
- **ERC-4337.** Accounts and bundlers are not addressed.
- **The app-facing side.** What `eth_sendTransaction`, `wallet_sendCalls` and WalletConnect return for a migrated account, beyond W-3.3 and W-8.1.
- **Cost.** Measured on a local chain on 2026-12-14: a 1 wei transfer costs 21,000 gas as a legacy transaction, 27,149 as a frame transaction with a secp256k1 proof, and 385,056 with a leanSPHINCS proof. The migration transaction of variant B cost 532,054. The leanSPHINCS figures are set by the 64 gas per byte data floor. No requirement says what a wallet tells the user about it.
- **Contracts that pay out only to an account without code** (pq-chain-analysis pattern PQ-26). Run in [stakes](stakes.md), row 11; no requirement covers it yet.
- **Other paths:** moving to a new account, going through ERC-4337 first, and doing nothing.

---

## Step 1. Detect

**User sees:** nothing yet.

The wallet reads what the account is on each chain and decides which variant applies. An account that is already migrated, or that is a contract, leaves the path here.

<!-- requirements:step-1 -->
**Wallet interface**

- [W-1.1](../../requirements/W-1.1.md) Classify the account from its raw code, per chain *(Derived)*
- [W-1.2](../../requirements/W-1.2.md) Never sign with the ECDSA key for a migrated account *(Derived)*
- [W-1.3](../../requirements/W-1.3.md) Pick the variant from the account's class *(Proposed)*
<!-- /requirements -->

## Step 2. Check before proposing

**User sees:** nothing yet, or a list of things to resolve first.

Retiring the key changes what the account can do in contracts that check its signature. The wallet finds those places before it offers anything.

<!-- requirements:step-2 -->
**Wallet interface**

- [W-2.1](../../requirements/W-2.1.md) List assets reachable only through the account's ECDSA signature *(Derived)*
- [W-2.2](../../requirements/W-2.2.md) Withdraw from a canonical paymaster the account owns *(Derived)*
- [W-2.3](../../requirements/W-2.3.md) List the roles the key holds in other contracts *(Proposed)*
- [W-2.4](../../requirements/W-2.4.md) Show pending transactions and outstanding signatures *(Proposed)*

**Apps**

- [A-2.1](../../requirements/A-2.1.md) Offer a path that does not need the user's ECDSA signature *(Proposed)*

**Can go wrong**

- [R-4](../../risks/R-4.md) A position can only be exited with the old signature
- [R-5](../../risks/R-5.md) The key is a signer somewhere else
- [R-6](../../risks/R-6.md) Someone relied on a signature that stops counting
- [R-7](../../risks/R-7.md) The old key still works somewhere
- [R-13](../../risks/R-13.md) A chain runs only part of the scope
<!-- /requirements -->

## Step 3. Propose and explain

**User sees:** "Upgrade this account", with what it changes.

The requirements of this step are interface invariants: what must hold on screen whatever the design.

<!-- requirements:step-3 -->
**Wallet interface**

- [W-3.1](../../requirements/W-3.1.md) Explicit user confirmation, treated as the highest privilege *(EIP)*
- [W-3.2](../../requirements/W-3.2.md) A separate confirmation that states the step is irreversible *(Proposed)*
- [W-3.3](../../requirements/W-3.3.md) A connected app cannot start or pre-fill the migration *(Proposed)*
- [W-3.4](../../requirements/W-3.4.md) Show the migration per chain *(Proposed)*
- [W-3.5](../../requirements/W-3.5.md) Show this account's findings before confirmation *(Proposed)*
- [W-3.6](../../requirements/W-3.6.md) Show the delegate and where it comes from *(Proposed)*

**Can go wrong**

- [R-4](../../risks/R-4.md) A position can only be exited with the old signature
- [R-5](../../risks/R-5.md) The key is a signer somewhere else
- [R-7](../../risks/R-7.md) The old key still works somewhere
- [R-10](../../risks/R-10.md) The user is led to a delegate they do not control
- [R-13](../../risks/R-13.md) A chain runs only part of the scope
<!-- /requirements -->

## Step 4. Create the post-quantum key

**User sees:** a new key being created and a backup to confirm.

<!-- requirements:step-4 -->
**Wallet interface**

- [W-4.1](../../requirements/W-4.1.md) Use the leanSPHINCS formats the protocol verifier expects *(EIP)*
- [W-4.2](../../requirements/W-4.2.md) Count signatures per key and stay under the limit *(Derived)*
- [W-4.3](../../requirements/W-4.3.md) Define backup and restore of the new key *(Proposed)*

**Hardware signer**

- [H-4.1](../../requirements/H-4.1.md) Generate, hold and sign with the leanSPHINCS key on the device *(Proposed)*

**Can go wrong**

- [R-8](../../risks/R-8.md) The key signs more than its limit
- [R-9](../../risks/R-9.md) The new key is lost
<!-- /requirements -->

## Step 5. Install the delegate

**User sees:** a transaction to approve (variant A), or nothing separate (variant B).

Most requirements here are on the delegate contract itself. They hold in both variants; only how the delegation is written differs.

<!-- requirements:step-5 -->
**Wallet interface**

- [W-5.1](../../requirements/W-5.1.md) Check the delegate before naming it *(EIP)*
- [W-5.2](../../requirements/W-5.2.md) Variant A: install the delegation with an EIP-7702 authorization *(Derived, variant A)*

**Smart contract (the wallet's delegate code)**

- [C-5.1](../../requirements/C-5.1.md) Approve only on a check that binds every sender frame *(EIP)*
- [C-5.2](../../requirements/C-5.2.md) Set the key in a setup call that only the account can make *(EIP)*
- [C-5.3](../../requirements/C-5.3.md) Authorize without the account's own ECDSA key *(EIP)*
- [C-5.4](../../requirements/C-5.4.md) Keep validation inside the public mempool rules *(Derived)*
- [C-5.5](../../requirements/C-5.5.md) Do not accept the old key after migration *(Derived)*
- [C-5.6](../../requirements/C-5.6.md) Answer isValidSignature with the new key *(Proposed)*
- [C-5.7](../../requirements/C-5.7.md) Keep a path to SETSELFDELEGATE, or say the delegate is permanent *(Derived)*
- [C-5.8](../../requirements/C-5.8.md) If the delegate vouches, vouch for one checked signature *(EIP)*

**Can go wrong**

- [R-1](../../risks/R-1.md) The delegate accepts only the account's own ECDSA key
- [R-2](../../risks/R-2.md) The delegate cannot run
- [R-3](../../risks/R-3.md) ECDSA is retired but the wallet holds no key
- [R-7](../../risks/R-7.md) The old key still works somewhere
- [R-10](../../risks/R-10.md) The user is led to a delegate they do not control
- [R-11](../../risks/R-11.md) The transaction is valid but nobody relays it
<!-- /requirements -->

## Step 6. Prove the new key works

**User sees:** a first transaction signed with the new key (variant A), or nothing separate (variant B).

This is the last point at which the old key can still undo everything. It is also where the transaction format has to be exactly right, so the tooling requirements sit here.

<!-- requirements:step-6 -->
**Wallet interface**

- [W-6.1](../../requirements/W-6.1.md) Variant A: use the new key once before retiring the old one *(Proposed, variant A)*
- [W-6.2](../../requirements/W-6.2.md) Variant B: prove the new key inside the migration transaction *(EIP, variant B)*
- [W-6.3](../../requirements/W-6.3.md) One pending frame transaction per account *(Derived)*

**Tooling (libraries, RPC, simulation)**

- [T-6.1](../../requirements/T-6.1.md) Encode the type 0x06 payload exactly *(EIP)*
- [T-6.2](../../requirements/T-6.2.md) Compute the signature hash with proofs elided *(EIP)*
- [T-6.3](../../requirements/T-6.3.md) Compute the transaction hash from the signature hash and the proofs *(EIP)*
- [T-6.4](../../requirements/T-6.4.md) Read frame receipts and derive the transaction status *(EIP)*
- [T-6.5](../../requirements/T-6.5.md) Give each proof frame exactly the gas its verifier needs *(EIP)*

**Can go wrong**

- [R-3](../../risks/R-3.md) ECDSA is retired but the wallet holds no key
- [R-9](../../risks/R-9.md) The new key is lost
- [R-11](../../risks/R-11.md) The transaction is valid but nobody relays it
- [R-12](../../risks/R-12.md) The stack is built against another revision
- [R-14](../../risks/R-14.md) Migrated without frames, the new key was never proved
<!-- /requirements -->

## Step 7. Retire the old key

**User sees:** the confirmation of step 3, then the result.

<!-- requirements:step-7 -->
**Wallet interface**

- [W-7.1](../../requirements/W-7.1.md) Variant A: retire the key with SETSELFDELEGATE from the account's own code *(EIP, variant A)*
- [W-7.2](../../requirements/W-7.2.md) Variant B: retire the key with the set-delegate operation *(EIP, variant B)*
- [W-7.3](../../requirements/W-7.3.md) Confirm the result on chain before telling the user *(Proposed)*

**Can go wrong**

- [R-1](../../risks/R-1.md) The delegate accepts only the account's own ECDSA key
- [R-2](../../risks/R-2.md) The delegate cannot run
- [R-3](../../risks/R-3.md) ECDSA is retired but the wallet holds no key
- [R-14](../../risks/R-14.md) Migrated without frames, the new key was never proved
<!-- /requirements -->

## Step 8. Live with it

**User sees:** an account that works as before, except where it does not.

What changes after migration: message signing, rotating the delegate, and what apps have to accept.

<!-- requirements:step-8 -->
**Wallet interface**

- [W-8.1](../../requirements/W-8.1.md) Stop producing ECDSA signatures for messages *(Derived)*
- [W-8.2](../../requirements/W-8.2.md) Rotate the delegate with the same care as the migration *(EIP)*

**Apps**

- [A-8.1](../../requirements/A-8.1.md) Check account code first, then ask the account *(Proposed)*
- [A-8.2](../../requirements/A-8.2.md) Budget the new ecrecover price *(Derived)*

**Can go wrong**

- [R-2](../../risks/R-2.md) The delegate cannot run
- [R-8](../../risks/R-8.md) The key signs more than its limit
<!-- /requirements -->

## Step 9. Other chains

**User sees:** the account's status chain by chain.

<!-- requirements:step-9 -->
**Wallet interface**

- [W-9.1](../../requirements/W-9.1.md) Track the account per chain *(Proposed)*
- [W-9.2](../../requirements/W-9.2.md) Repeat the path on each chain, with the delegate that exists there *(Proposed)*
- [W-9.3](../../requirements/W-9.3.md) Know which parts of the scope a chain runs before proposing migration there *(Proposed)*

**Smart contract (the wallet's delegate code)**

- [C-9.1](../../requirements/C-9.1.md) Verify the new key in contract code where frame claims do not exist *(Proposed)*

**Can go wrong**

- [R-2](../../risks/R-2.md) The delegate cannot run
- [R-7](../../risks/R-7.md) The old key still works somewhere
- [R-13](../../risks/R-13.md) A chain runs only part of the scope
- [R-14](../../risks/R-14.md) Migrated without frames, the new key was never proved
<!-- /requirements -->

---

Whether each step can be built and tested today: [implementable.md](implementable.md).

Something to test your code against: [test-flow.md](test-flow.md).
