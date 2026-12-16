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

- [W-1.1](../../requirements.md#W-1.1): recognise a migrated account (`0xef0101`). Other wallets will create them.
- [W-1.2](../../requirements.md#W-1.2): do not sign with the ECDSA key for such an account.
- [A-8.2](../../requirements.md#A-8.2): `ecrecover` costs more for every account, so fixed gas amounts fail.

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

In variant B, steps 5 to 7 happen in one transaction. Its frames are in [W-6.2](../../requirements.md#W-6.2), taken from the EIP.

### Variant A, transaction by transaction

The EIPs give no sequence for variant A. This one is our proposal, and its second transaction rests on an open question ([Q-13](../../open-questions.md#Q-13)).

| # | Transaction | Signed by | What it does | Account code after |
|---|---|---|---|---|
| 1 | Type 4 (EIP-7702) | ECDSA key | Installs the delegation to the new delegate ([W-5.2](../../requirements.md#W-5.2)) | `0xef0100 || delegate` |
| 2 | Frame transaction | ECDSA key and new key, one proof frame each | The delegate, which holds no key yet, approves on the secp256k1 claim for the account; a `SENDER` frame runs the setup, which tests the leanSPHINCS claim and stores the key ([C-5.2](../../requirements.md#C-5.2)) | unchanged |
| 3 | Frame transaction | New key only | Any action. Shows the new key works ([W-6.1](../../requirements.md#W-6.1)) | unchanged |
| 4 | Frame transaction | New key only | A `SENDER` frame calls the delegate function that executes `SETSELFDELEGATE` ([W-7.1](../../requirements.md#W-7.1)) | `0xef0101 || delegate` |

- An account already delegated to the wallet's earlier delegate starts at transaction 1 with the new delegate's address. The new delegate must not rely on storage the earlier one left ([C-5.2](../../requirements.md#C-5.2)).
- After transaction 2 the delegate must stop accepting the ECDSA key ([C-5.5](../../requirements.md#C-5.5)).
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
- **Contracts that pay out only to an account without code** (pq-chain-analysis pattern PQ-26). Run in [stakes](results.md#stakes), row 11; no requirement covers it yet.
- **Other paths:** moving to a new account, going through ERC-4337 first, and doing nothing.

---

## Step 1. Detect

**User sees:** nothing yet.

The wallet reads what the account is on each chain and decides which variant applies. An account that is already migrated, or that is a contract, leaves the path here.

**Wallet interface**

- [W-1.1](../../requirements.md#W-1.1) Classify the account from its raw code, per chain *(Derived)*
- [W-1.2](../../requirements.md#W-1.2) Never sign with the ECDSA key for a migrated account *(Derived)*
- [W-1.3](../../requirements.md#W-1.3) Pick the variant from the account's class *(Proposed)*

## Step 2. Check before proposing

**User sees:** nothing yet, or a list of things to resolve first.

Retiring the key changes what the account can do in contracts that check its signature. The wallet finds those places before it offers anything.

**Wallet interface**

- [W-2.1](../../requirements.md#W-2.1) List assets reachable only through the account's ECDSA signature *(Derived)*
- [W-2.2](../../requirements.md#W-2.2) Withdraw from a canonical paymaster the account owns *(Derived)*
- [W-2.3](../../requirements.md#W-2.3) List the roles the key holds in other contracts *(Proposed)*
- [W-2.4](../../requirements.md#W-2.4) Show pending transactions and outstanding signatures *(Proposed)*

**Apps**

- [A-2.1](../../requirements.md#A-2.1) Offer a path that does not need the user's ECDSA signature *(Proposed)*

**Can go wrong**

- [R-4](../../risks.md#R-4) A position can only be exited with the old signature
- [R-5](../../risks.md#R-5) The key is a signer somewhere else
- [R-6](../../risks.md#R-6) Someone relied on a signature that stops counting
- [R-7](../../risks.md#R-7) The old key still works somewhere
- [R-13](../../risks.md#R-13) A chain runs only part of the scope

## Step 3. Propose and explain

**User sees:** "Upgrade this account", with what it changes.

The requirements of this step are interface invariants: what must hold on screen whatever the design.

**Wallet interface**

- [W-3.1](../../requirements.md#W-3.1) Explicit user confirmation, treated as the highest privilege *(EIP)*
- [W-3.2](../../requirements.md#W-3.2) A separate confirmation that states the step is irreversible *(Proposed)*
- [W-3.3](../../requirements.md#W-3.3) A connected app cannot start or pre-fill the migration *(Proposed)*
- [W-3.4](../../requirements.md#W-3.4) Show the migration per chain *(Proposed)*
- [W-3.5](../../requirements.md#W-3.5) Show this account's findings before confirmation *(Proposed)*
- [W-3.6](../../requirements.md#W-3.6) Show the delegate and where it comes from *(Proposed)*

**Can go wrong**

- [R-4](../../risks.md#R-4) A position can only be exited with the old signature
- [R-5](../../risks.md#R-5) The key is a signer somewhere else
- [R-7](../../risks.md#R-7) The old key still works somewhere
- [R-10](../../risks.md#R-10) The user is led to a delegate they do not control
- [R-13](../../risks.md#R-13) A chain runs only part of the scope

## Step 4. Create the post-quantum key

**User sees:** a new key being created and a backup to confirm.

**Wallet interface**

- [W-4.1](../../requirements.md#W-4.1) Use the leanSPHINCS formats the protocol verifier expects *(EIP)*
- [W-4.2](../../requirements.md#W-4.2) Count signatures per key and stay under the limit *(Derived)*
- [W-4.3](../../requirements.md#W-4.3) Define backup and restore of the new key *(Proposed)*

**Hardware signer**

- [H-4.1](../../requirements.md#H-4.1) Generate, hold and sign with the leanSPHINCS key on the device *(Proposed)*

**Can go wrong**

- [R-8](../../risks.md#R-8) The key signs more than its limit
- [R-9](../../risks.md#R-9) The new key is lost

## Step 5. Install the delegate

**User sees:** a transaction to approve (variant A), or nothing separate (variant B).

Most requirements here are on the delegate contract itself. They hold in both variants; only how the delegation is written differs.

**Wallet interface**

- [W-5.1](../../requirements.md#W-5.1) Check the delegate before naming it *(EIP)*
- [W-5.2](../../requirements.md#W-5.2) Variant A: install the delegation with an EIP-7702 authorization *(Derived, variant A)*

**Smart contract (the wallet's delegate code)**

- [C-5.1](../../requirements.md#C-5.1) Approve only on a check that binds every sender frame *(EIP)*
- [C-5.2](../../requirements.md#C-5.2) Set the key in a setup call that only the account can make *(EIP)*
- [C-5.3](../../requirements.md#C-5.3) Authorize without the account's own ECDSA key *(EIP)*
- [C-5.4](../../requirements.md#C-5.4) Keep validation inside the public mempool rules *(Derived)*
- [C-5.5](../../requirements.md#C-5.5) Do not accept the old key after migration *(Derived)*
- [C-5.6](../../requirements.md#C-5.6) Answer isValidSignature with the new key *(Proposed)*
- [C-5.7](../../requirements.md#C-5.7) Keep a path to SETSELFDELEGATE, or say the delegate is permanent *(Derived)*
- [C-5.8](../../requirements.md#C-5.8) If the delegate vouches, vouch for one checked signature *(EIP)*

**Can go wrong**

- [R-1](../../risks.md#R-1) The delegate accepts only the account's own ECDSA key
- [R-2](../../risks.md#R-2) The delegate cannot run
- [R-3](../../risks.md#R-3) ECDSA is retired but the wallet holds no key
- [R-7](../../risks.md#R-7) The old key still works somewhere
- [R-10](../../risks.md#R-10) The user is led to a delegate they do not control
- [R-11](../../risks.md#R-11) The transaction is valid but nobody relays it

## Step 6. Prove the new key works

**User sees:** a first transaction signed with the new key (variant A), or nothing separate (variant B).

This is the last point at which the old key can still undo everything. It is also where the transaction format has to be exactly right, so the tooling requirements sit here.

**Wallet interface**

- [W-6.1](../../requirements.md#W-6.1) Variant A: use the new key once before retiring the old one *(Proposed, variant A)*
- [W-6.2](../../requirements.md#W-6.2) Variant B: prove the new key inside the migration transaction *(EIP, variant B)*
- [W-6.3](../../requirements.md#W-6.3) One pending frame transaction per account *(Derived)*

**Tooling (libraries, RPC, simulation)**

- [T-6.1](../../requirements.md#T-6.1) Encode the type 0x06 payload exactly *(EIP)*
- [T-6.2](../../requirements.md#T-6.2) Compute the signature hash with proofs elided *(EIP)*
- [T-6.3](../../requirements.md#T-6.3) Compute the transaction hash from the signature hash and the proofs *(EIP)*
- [T-6.4](../../requirements.md#T-6.4) Read frame receipts and derive the transaction status *(EIP)*
- [T-6.5](../../requirements.md#T-6.5) Give each proof frame exactly the gas its verifier needs *(EIP)*

**Can go wrong**

- [R-3](../../risks.md#R-3) ECDSA is retired but the wallet holds no key
- [R-9](../../risks.md#R-9) The new key is lost
- [R-11](../../risks.md#R-11) The transaction is valid but nobody relays it
- [R-12](../../risks.md#R-12) The stack is built against another revision
- [R-14](../../risks.md#R-14) Migrated without frames, the new key was never proved

## Step 7. Retire the old key

**User sees:** the confirmation of step 3, then the result.

**Wallet interface**

- [W-7.1](../../requirements.md#W-7.1) Variant A: retire the key with SETSELFDELEGATE from the account's own code *(EIP, variant A)*
- [W-7.2](../../requirements.md#W-7.2) Variant B: retire the key with the set-delegate operation *(EIP, variant B)*
- [W-7.3](../../requirements.md#W-7.3) Confirm the result on chain before telling the user *(Proposed)*

**Can go wrong**

- [R-1](../../risks.md#R-1) The delegate accepts only the account's own ECDSA key
- [R-2](../../risks.md#R-2) The delegate cannot run
- [R-3](../../risks.md#R-3) ECDSA is retired but the wallet holds no key
- [R-14](../../risks.md#R-14) Migrated without frames, the new key was never proved

## Step 8. Live with it

**User sees:** an account that works as before, except where it does not.

What changes after migration: message signing, rotating the delegate, and what apps have to accept.

**Wallet interface**

- [W-8.1](../../requirements.md#W-8.1) Stop producing ECDSA signatures for messages *(Derived)*
- [W-8.2](../../requirements.md#W-8.2) Rotate the delegate with the same care as the migration *(EIP)*

**Apps**

- [A-8.1](../../requirements.md#A-8.1) Check account code first, then ask the account *(Proposed)*
- [A-8.2](../../requirements.md#A-8.2) Budget the new ecrecover price *(Derived)*
- [A-8.3](../../requirements.md#A-8.3) Recognise a migrated account wherever a delegated one is recognised *(Proposed)*

**Can go wrong**

- [R-2](../../risks.md#R-2) The delegate cannot run
- [R-8](../../risks.md#R-8) The key signs more than its limit

## Step 9. Other chains

**User sees:** the account's status chain by chain.

**Wallet interface**

- [W-9.1](../../requirements.md#W-9.1) Track the account per chain *(Proposed)*
- [W-9.2](../../requirements.md#W-9.2) Repeat the path on each chain, with the delegate that exists there *(Proposed)*
- [W-9.3](../../requirements.md#W-9.3) Know which parts of the scope a chain runs before proposing migration there *(Proposed)*

**Smart contract (the wallet's delegate code)**

- [C-9.1](../../requirements.md#C-9.1) Verify the new key in contract code where frame claims do not exist *(Proposed)*

**Can go wrong**

- [R-2](../../risks.md#R-2) The delegate cannot run
- [R-7](../../risks.md#R-7) The old key still works somewhere
- [R-13](../../risks.md#R-13) A chain runs only part of the scope
- [R-14](../../risks.md#R-14) Migrated without frames, the new key was never proved

---

Whether each step can be built and tested today: [implementable.md](#buildable).

Something to test your code against: [test-flow.md](results.md#flow).

## <a id="buildable"></a>Can this path be built today?

Read on 2026-12-13. "Today" means with released tools and a network a team can reach.

Short answer: the chain side of the path runs today on a local chain. We ran both variants end to end on 2026-12-14, on a local chain and on hegota-devnet-0, with a delegate in raw assembly and the reference signer. What a team cannot do yet is build it with released tools: no compiler, no library release, no signer in a wallet's language. Step 2 has no data source, and steps 8 and 9 wait on open questions.

| Step | Can be built | Can be tested on | Blocked or slowed by |
|---|---|---|---|
| 1. Detect | Yes | Any network, with fixtures | [G-2](../../gaps.md#G-2): no library helper; a few lines to write by hand |
| 2. Check before proposing | No | Nowhere | [G-1](../../gaps.md#G-1): nothing returns the positions tied to an account's key |
| 3. Propose and explain | Yes | Interface review | Depends on step 2 for its content |
| 4. Create the key | Partly | Reference implementation | [G-7](../../gaps.md#G-7): reference signer is Python; scheme under audit ([Q-8](../../open-questions.md#Q-8)); no derivation standard ([Q-3](../../open-questions.md#Q-3)); hardware unknown ([Q-4](../../open-questions.md#Q-4)) |
| 5. Install the delegate | Partly | Local network | [G-9](../../gaps.md#G-9): no released compiler knows the instructions; [G-5](../../gaps.md#G-5): no shared library; [G-4](../../gaps.md#G-4): no mempool-rule checker |
| 6. Prove the new key | Partly | Vectors; local network | [G-3](../../gaps.md#G-3): library support is in open pull requests; [G-8](../../gaps.md#G-8): RPC definitions not merged |
| 7. Retire the old key | Partly | Local network | Opcode number provisional ([Q-1](../../open-questions.md#Q-1)); same library gaps as step 6 |
| 8. Live with it | Partly | Local network | How a migrated account signs messages is not settled ([Q-5](../../open-questions.md#Q-5), [Q-6](../../open-questions.md#Q-6)) |
| 9. Other chains | No | Nowhere | No other chain has announced support ([Q-10](../../open-questions.md#Q-10)) |

### What can be started now

None of this needs a network or an unreleased tool.

| Who | Do | Requirements |
|---|---|---|
| Wallet, interface | Classify accounts into the four classes, and stop offering ECDSA signing to a migrated one | [W-1.1](../../requirements.md#W-1.1), [W-1.2](../../requirements.md#W-1.2) |
| Wallet, contract | Read your current delegate: does it authorize with anything other than the account's own ECDSA key? | [C-5.3](../../requirements.md#C-5.3), [C-5.5](../../requirements.md#C-5.5), risk [R-1](../../risks.md#R-1) |
| Wallet, interface | Design the confirmation and decide how app requests that would trigger migration are refused | [W-3.1](../../requirements.md#W-3.1) to [W-3.6](../../requirements.md#W-3.6) |
| Library | Reproduce the official transaction vectors and the [flow fixtures](results.md#flow) | [T-6.1](../../requirements.md#T-6.1), [T-6.2](../../requirements.md#T-6.2), [T-6.3](../../requirements.md#T-6.3) |
| Signer | Reproduce the leanSPHINCS vectors with your implementation | [W-4.1](../../requirements.md#W-4.1) |
| App | Search for fixed gas on `ecrecover`, and for signature checks that try `ecrecover` before asking the account | [A-8.1](../../requirements.md#A-8.1), [A-8.2](../../requirements.md#A-8.2) |
| App | List the functions a migrated user could no longer call | [A-2.1](../../requirements.md#A-2.1) |
| Wallet, hardware | Ask your hardware vendors the questions of [Q-4](../../open-questions.md#Q-4) | [H-4.1](../../requirements.md#H-4.1) |

What we are waiting on, and from whom, is in [PM.md](../../PM.md).

### Not confirmed by us

- Which client did what on the devnet: its RPC is load-balanced and does not say. Clients already disagree on receipts and on pool admission ([O-9](../../observations.md#O-9), [O-10](../../observations.md#O-10)).
- The public mempool rules, one by one. The transactions of migrated accounts were relayed and included on the devnet, which answers [Q-7](../../open-questions.md#Q-7) for that network on that day; no transaction was built to probe each rule.
- Everything that concerns a wallet's interface.
