# Requirements

One thing one domain must do at one step of the path, that a team can test. The rules for writing one are in [AGENTS.md](AGENTS.md).

- `status`: `eip` (the EIP states it), `derived` (the EIP states a rule; that this actor must act on it is our reading), `proposed` (ours).
- `checkable`: `review` (today, by reading code or the interface); `vectors` (today, against published test vectors); `local` (on a local network); `devnet` (on hegota-devnet-0, once it is open); `no` (not yet: nothing can check it).

To check a stack: copy your domain's table and add a result column (met, not met, not applicable, could not check).

## <a id="wallet-interface"></a>Wallet interface

| Id | Requirement | Step | Status | Checkable |
|---|---|---|---|---|
| [W-1.1](#W-1.1) | Classify the account from its raw code, per chain | 1 | derived | review |
| [W-1.2](#W-1.2) | Never sign with the ECDSA key for a migrated account | 1 | derived | devnet |
| [W-1.3](#W-1.3) | Pick the variant from the account's class | 1 | proposed | review |
| [W-2.1](#W-2.1) | List assets reachable only through the account's ECDSA signature | 2 | derived | no |
| [W-2.2](#W-2.2) | Withdraw from a canonical paymaster the account owns | 2 | derived | local |
| [W-2.3](#W-2.3) | List the roles the key holds in other contracts | 2 | proposed | no |
| [W-2.4](#W-2.4) | Show pending transactions and outstanding signatures | 2 | proposed | devnet |
| [W-3.1](#W-3.1) | Explicit user confirmation, treated as the highest privilege | 3 | eip | review |
| [W-3.2](#W-3.2) | A separate confirmation that states the step is irreversible | 3 | proposed | review |
| [W-3.3](#W-3.3) | A connected app cannot start or pre-fill the migration | 3 | proposed | review |
| [W-3.4](#W-3.4) | Show the migration per chain | 3 | proposed | review |
| [W-3.5](#W-3.5) | Show this account's findings before confirmation | 3 | proposed | review |
| [W-3.6](#W-3.6) | Show the delegate and where it comes from | 3 | proposed | review |
| [W-4.1](#W-4.1) | Use the leanSPHINCS formats the protocol verifier expects | 4 | eip | vectors |
| [W-4.2](#W-4.2) | Count signatures per key and stay under the limit | 4 | derived | review |
| [W-4.3](#W-4.3) | Define backup and restore of the new key | 4 | proposed | review |
| [W-5.1](#W-5.1) | Check the delegate before naming it | 5 | eip | review |
| [W-5.2](#W-5.2) | Variant A: install the delegation with an EIP-7702 authorization | 5 | derived | devnet |
| [W-6.1](#W-6.1) | Variant A: use the new key once before retiring the old one | 6 | proposed | devnet |
| [W-6.2](#W-6.2) | Variant B: prove the new key inside the migration transaction | 6 | eip | devnet |
| [W-6.3](#W-6.3) | One pending frame transaction per account | 6 | derived | devnet |
| [W-7.1](#W-7.1) | Variant A: retire the key with SETSELFDELEGATE from the account's own code | 7 | eip | devnet |
| [W-7.2](#W-7.2) | Variant B: retire the key with the set-delegate operation | 7 | eip | devnet |
| [W-7.3](#W-7.3) | Confirm the result on chain before telling the user | 7 | proposed | devnet |
| [W-8.1](#W-8.1) | Stop producing ECDSA signatures for messages | 8 | derived | devnet |
| [W-8.2](#W-8.2) | Rotate the delegate with the same care as the migration | 8 | eip | local |
| [W-9.1](#W-9.1) | Track the account per chain | 9 | proposed | review |
| [W-9.2](#W-9.2) | Repeat the path on each chain, with the delegate that exists there | 9 | proposed | no |
| [W-9.3](#W-9.3) | Know which parts of the scope a chain runs before proposing migration there | 9 | proposed | no |

### <a id="W-1.1"></a>W-1.1 Classify the account from its raw code, per chain

`step: 1` · `kind: rule` · `status: derived` · `variant: both` · `checkable: review`

- **Source:** [EIP-7851, Specification](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#specification)
- **Verify:** Unit test with one fixture per class; then against accounts on the devnet
- **Linked:** [G-2](gaps.md#G-2)

The wallet reads the account's raw code on each chain it supports and puts the account in exactly one of four classes.

**Detail**

| Raw code | Class |
|---|---|
| empty | plain account |
| 23 bytes, starts with `0xef0100` | ECDSA-enabled delegation (EIP-7702) |
| 23 bytes, starts with `0xef0101` | ECDSA-disabled delegation (migrated) |
| anything else | contract |

- Read with `eth_getCode(address, "latest")`. Do not follow the delegation: the class is decided by the 23 bytes themselves.
- The last 20 bytes of an indicator are the delegate address.
- A wallet that only tests for the `0xef0100` prefix reads a migrated account as not delegated.

**How to check**

Four fixtures, one per row, each classified correctly. On the devnet: an account before and after migration changes class from the first or second row to the third.

### <a id="W-1.2"></a>W-1.2 Never sign with the ECDSA key for a migrated account

`step: 1` · `kind: rule` · `status: derived` · `variant: both` · `checkable: devnet`

- **Source:** [EIP-7851, Validation](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#validation)
- **Verify:** Official tests `test_locked_accounts.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip7851_code_controlled_delegation

For an account whose code is 23 bytes starting with `0xef0101`, the wallet builds no ECDSA-authenticated transaction (types 0 to 4) and no EIP-7702 authorization signed by that account.

**Detail**

- An ECDSA-authenticated transaction from such a sender is invalid and must not be included; pools reject it.
- An EIP-7702 authorization signed by such an account is skipped.
- Pools also evict pending ECDSA transactions once the sender becomes ECDSA-disabled.

**How to check**

Submit a type 2 transaction from a migrated account to a devnet node: it is rejected. Include an authorization signed by the account in someone else's type 4 transaction: it is skipped and the account's code does not change. The wallet's send flow for that account offers neither.

### <a id="W-1.3"></a>W-1.3 Pick the variant from the account's class

`step: 1` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Manual: walk each class through the wallet's flow

The wallet offers variant A to an account that holds an ECDSA-enabled delegation, variant B to a plain account, and offers nothing to a migrated account or a contract.

**Detail**

- Variant A, staged: the account holds (or first installs) a `0xef0100` delegation to the wallet's code, uses the new key, then the wallet's code executes `SETSELFDELEGATE`.
- Variant B, single transaction: a plain account uses the set-delegate operation of the EIP-8141 default code.
- A plain account may also take variant A by installing an EIP-7702 delegation first; the wallet states which one it uses.

**How to check**

Walk one account of each class of W-1.1 through the wallet's flow. Expected: a delegated account is offered variant A, a plain account variant B (or A, if the wallet says so), a migrated account and a contract are offered nothing.

### <a id="W-2.1"></a>W-2.1 List assets reachable only through the account's ECDSA signature

`step: 2` · `kind: rule` · `status: derived` · `variant: both` · `checkable: no`

- **Source:** [EIP-8141, Accounts After Set-delegate](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate)
- **Verify:** Manual, against a test account with a permit-only position; no tool exists yet
- **Linked:** [R-4](risks.md#R-4), [G-1](gaps.md#G-1), [G-10](gaps.md#G-10), [G-12](gaps.md#G-12), [G-13](gaps.md#G-13)

Before proposing migration, the wallet lists the assets and positions that only the account's own ECDSA signature can move and, unless its delegate vouches for such signatures (C-5.8), has the user move them or arrange another authorization path first.

**Detail**

- With EIP-8151 active, `ecRecover` returns nothing for the account once the delegation is written, unless the account vouches for that exact input.
- The EIP addresses the owner: "If the wallet cannot vouch, the owner should move assets accessible only through such signatures or arrange another authorization path before migration." That the wallet finds these assets for the owner is our reading.
- What "reachable only through a signature" means in practice: an exit, claim or withdrawal function that checks `ecrecover(...) == user` and has no direct-call equivalent.

**How to check**

A test account holding a position in a contract whose only exit checks the user's signature is flagged before the confirmation screen.

### <a id="W-2.2"></a>W-2.2 Withdraw from a canonical paymaster the account owns

`step: 2` · `kind: rule` · `status: derived` · `variant: both` · `checkable: local`

- **Source:** [EIP-8141, Accounts After Set-delegate](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate)
- **Verify:** Manual: account that is `owner` of a canonical paymaster instance
- **Linked:** [R-7](risks.md#R-7)

If the account is the `owner` of a canonical paymaster instance, the wallet has the user withdraw from it before migration.

**Detail**

- The EIP addresses the owner: "The owner should withdraw from such a paymaster before the operation." That the wallet prompts for it is our reading.
- `HASCLAIM` does not look at the account's code. A contract that tests a secp256k1 claim for the account keeps accepting the old key after migration.
- The canonical paymaster approves payment on `HASCLAIM(SECP256K1_VERIFIER, owner, TXPARAM(0x08))`, so whoever holds or breaks the old key can still spend its balance on fees.

**How to check**

On a local network, deploy a canonical paymaster instance owned by the test account and fund it. Expected: the wallet flags it before the confirmation screen and offers the withdrawal.

### <a id="W-2.3"></a>W-2.3 List the roles the key holds in other contracts

`step: 2` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: no`

- **Source:** pq-chain-analysis patterns PQ-17 and PQ-19
- **Verify:** Manual, against a test account that is an owner of a multisig
- **Linked:** [R-5](risks.md#R-5), [G-1](gaps.md#G-1), [G-10](gaps.md#G-10), [G-11](gaps.md#G-11)

The wallet lists the contracts in which the account's address is a signer (multisig owner, fixed signer, operator, guardian) and, for each, either confirms the contract accepts the migrated account another way or has the user rotate the role first.

**Detail**

- Another way means: an on-chain approval the account can send itself, or a contract-signature path (ERC-1271) that the new delegate answers.
- A contract with fixed signers and `ecrecover` only has no other way: the role must be given up or the funds moved before migration.

**How to check**

A test account that is one owner of a multisig with off-chain ECDSA confirmations is flagged, with the available alternative named.

### <a id="W-2.4"></a>W-2.4 Show pending transactions and outstanding signatures

`step: 2` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: devnet`

- **Source:** EIP-7851, Validation (pools evict pending ECDSA transactions)
- **Verify:** Manual: migrate with a pending legacy transaction and an open signed order
- **Linked:** [R-6](risks.md#R-6), [G-14](gaps.md#G-14)

The wallet shows the account's pending ECDSA-signed transactions and every message it signed for the account that has not expired (orders, permits, vouchers), and migrates only after the user has seen them. A wallet that keeps no record of signed messages says so on that screen.

**Detail**

- Pending ECDSA transactions are evicted once the account is ECDSA-disabled.
- A signed message another party still holds stops verifying through `ecRecover` after migration. The other party may lose what it relied on.

**How to check**

Start a migration while a type 2 transaction of the account is pending and an order signed by the account is open. Expected: both appear on a screen the user has to pass before confirming.

### <a id="W-3.1"></a>W-3.1 Explicit user confirmation, treated as the highest privilege

`step: 3` · `kind: ui-invariant` · `status: eip` · `variant: both` · `checkable: review`

- **Source:** [EIP-7851, Security Considerations](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#security-considerations)
- **Verify:** Interface review

The wallet executes `SETSELFDELEGATE`, or the set-delegate operation, only after explicit user confirmation, and treats it as the highest privilege.

**Source text**

> "Wallets should expose `SETSELFDELEGATE` only after explicit user confirmation and treat it as the highest privilege."

**Detail**

- Highest privilege, as we read it: no session key, spending limit, automation or batch can trigger it.
- The same applies to every later change of the delegate (step 8).
- What the confirmation has to look like is in W-3.2, which is a proposal.

**How to check**

Try to reach the migration from each automated route the wallet has (session key, batch, scheduled action, app request). Expected: none reaches it without the confirmation.

### <a id="W-3.2"></a>W-3.2 A separate confirmation that states the step is irreversible

`step: 3` · `kind: ui-invariant` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** EIP-7851, Security Considerations (the fact is in the EIP, the interface rule is ours)
- **Verify:** Interface review

The confirmation is its own screen, not the ordinary transaction approval. It states that the old key can never be restored, and no wallet text describes the migration as something the user can undo.

**How to check**

Read every string of the flow. Expected: the confirmation is a distinct screen, it says the old key cannot be restored, and nothing says or implies undo.

### <a id="W-3.3"></a>W-3.3 A connected app cannot start or pre-fill the migration

`step: 3` · `kind: ui-invariant` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Send the wallet a request from a test app that tries to trigger migration or name a delegate
- **Linked:** [R-10](risks.md#R-10)

The migration starts only from the wallet's own interface. No request from a connected app can start it, pre-fill it, or supply the delegate address.

**Detail**

- The concrete case: for an account without code, a call to the account's own address with data `0xca5eb5e1 || delegate` is the set-delegate operation (W-7.2). A wallet that turns calls requested by an app (`eth_sendTransaction`, `wallet_sendCalls`) into `SENDER` frames must refuse any such call, or the app retires the key through an ordinary approval.
- The same goes for a call into the delegate's function that executes `SETSELFDELEGATE`.
- EIP-7702 takes the same position for authorizations: a wallet should not let an app suggest the code an account delegates to.

**How to check**

From a test app connected to a plain account, request a call to the account's own address with data `0xca5eb5e1` followed by any 20-byte address. Expected: the wallet refuses it or shows the migration confirmation of W-3.1; it never signs it as an ordinary transaction. Repeat with a call to the delegate's rotation function on a migrated account.

### <a id="W-3.4"></a>W-3.4 Show the migration per chain

`step: 3` · `kind: ui-invariant` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Interface review with an account active on two chains
- **Linked:** [R-7](risks.md#R-7)

The wallet shows, chain by chain, where the account will be migrated by this action and where the old key stays in control.

**How to check**

With an account active on two chains, open the confirmation. Expected: it names the chain being migrated and lists the other as still on the old key.

### <a id="W-3.5"></a>W-3.5 Show this account's findings before confirmation

`step: 3` · `kind: ui-invariant` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Interface review with the test accounts of step 2
- **Linked:** [R-4](risks.md#R-4), [R-5](risks.md#R-5), [G-12](gaps.md#G-12)

The confirmation lists the findings of step 2 for this account. An unresolved finding that would lock funds blocks the confirmation until the user resolves or explicitly overrides it.

**How to check**

With the test accounts of step 2, open the confirmation. Expected: each finding is listed, and a finding that would lock funds disables the confirm action until resolved or overridden.

### <a id="W-3.6"></a>W-3.6 Show the delegate and where it comes from

`step: 3` · `kind: ui-invariant` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Interface review
- **Linked:** [R-10](risks.md#R-10)

The confirmation shows the delegate address and identifies it as code the wallet ships, by checking the address and its code hash against a list built into the wallet. A delegate the wallet does not recognise is refused, or shown with a warning that this code will fully control the account.

**How to check**

Start a migration naming a delegate that is not on the wallet's list. Expected: refusal, or a warning that this code will fully control the account.

### <a id="W-4.1"></a>W-4.1 Use the leanSPHINCS formats the protocol verifier expects

`step: 4` · `kind: rule` · `status: eip` · `variant: both` · `checkable: vectors`

- **Source:** [EIP-8141, Protocol Verifiers](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#protocol-verifiers)
- **Verify:** Vectors `leansphincs_vectors.json` and tests `test_protocol_verifier_calls.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions; reference signer `evm/sphincs.py` in ethereum/lean-sphincs
- **Linked:** [G-7](gaps.md#G-7), [Q-8](open-questions.md#Q-8)

Keys, signatures and proofs use exactly the encodings of `LEANSPHINCS_VERIFIER`.

**Source text**

The table below restates the section's verifier table and its `leansphincs_verifier` code. Nothing is added.

**Detail**

| Item | Value |
|---|---|
| Public key `pk` | 36 bytes: `PK.seed` (18) followed by `PK.root` (18) |
| Claim `key` | `keccak256(pk)`, 32 bytes |
| Signature | 5,646 bytes |
| Proof (the tail of the proof frame's data) | `pk || signature`, 5,682 bytes |
| Signed message | the 32-byte `msg` followed by four zero bytes |
| Verifier input | `key || msg || pk || signature`, 5,746 bytes |
| Verification gas | 21,200 |
| Scheme | `formal/Scheme/Spec.lean` of ethereum/lean-sphincs at commit `e03316df` |

- The verifier address `0x81a3` is a provisional devnet assignment.
- The lean-sphincs repository states the scheme is under audit and may change.

**How to check**

A signature made by the wallet verifies with the reference implementation, and a proof frame carrying it is accepted on the devnet.

### <a id="W-4.2"></a>W-4.2 Count signatures per key and stay under the limit

`step: 4` · `kind: rule` · `status: derived` · `variant: both` · `checkable: review`

- **Source:** [EIP-8141, leanSPHINCS Signature Limit](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#leansphincs-signature-limit)
- **Verify:** Unit test of the counter; manual restore on a second device
- **Linked:** [R-8](risks.md#R-8), [G-7](gaps.md#G-7)

The wallet counts the signing requests made with each leanSPHINCS key and stops signing with a key before its limit. When a key is restored on several devices, the wallet states how the count is shared, or gives each device a share of the limit.

**Detail**

- Limit: 340,000 for a key of the standard profile, 32,610,000 for the automated profile. The profile is fixed at key generation.
- The protocol does not count. The EIP's "must count" addresses a high-volume signer such as a paymaster; applying it to every wallet is our reading.
- Replacing the key needs a function in the delegate that stores a new key; no requirement here covers it yet.
- The EIP says every distinct message counts; the lean-sphincs README says a signing limit counts every signing request, including repeated ones. Count every request.
- The scheme is stateless, so one key can sign from several devices and be restored from a backup. The count therefore has to follow the key, not the device.

**How to check**

Sign N messages and read the counter: it shows N. Restore the key on a second device and sign: the wallet shows how the two counts combine.

### <a id="W-4.3"></a>W-4.3 Define backup and restore of the new key

`step: 4` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** EIP-8141, leanSPHINCS signatures (the scheme is stateless and can be restored from a backup)
- **Verify:** Manual: restore on a second device and sign
- **Linked:** [R-9](risks.md#R-9), [Q-3](open-questions.md#Q-3)

The wallet defines how the 32-byte secret seed of the leanSPHINCS key is generated, backed up and restored, and tells the user that after migration this key is the only way into the account.

**Detail**

- No standard exists for deriving a leanSPHINCS key from an existing mnemonic. A wallet that derives one states its method.

**How to check**

Create a key, back it up, wipe the wallet, restore, and sign. Expected: the same public key, and a valid signature.

### <a id="W-5.1"></a>W-5.1 Check the delegate before naming it

`step: 5` · `kind: rule` · `status: eip` · `variant: both` · `checkable: review`

- **Source:** [EIP-7851, Security Considerations](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#security-considerations)
- **Verify:** Unit test with a delegate of each bad kind; local network
- **Linked:** [R-2](risks.md#R-2), [R-10](risks.md#R-10), [G-2](gaps.md#G-2)

Before naming a delegate, the wallet checks that the address holds code, that this code is not a delegation indicator, that the address is not a precompile, and that the code was not deployed by the transaction that names it.

**Source text**

> "Wallet code must verify the new delegate before naming it."

> "The wallet must also check that the new delegate holds code that is not a delegation indicator."

EIP-8141, on the set-delegate operation, adds: "The software that builds the transaction has to check it."

**Detail**

- The protocol does not check. A delegate that is a precompile or is itself delegated resolves to code that cannot execute: the account can never act again.
- A delegate that holds no code yet leaves the account unusable until code is deployed there, and whoever can deploy at that address then controls the account.
- A delegate created in the same transaction can still be removed by `SELFDESTRUCT` (EIP-8141, Accounts After Set-delegate).
- Precompile here means every address in the range EIP-1352 reserves for precompiles, which also holds the protocol verifiers `0x81a1` and `0x81a3`.
- A call that follows in the same transaction does not prove the delegate holds code: a call to an account without code succeeds.

**How to check**

The wallet refuses each of: an address without code, a precompile, an address holding `0xef0100...`, an address holding `0xef0101...`, the account itself, a contract deployed earlier in the same transaction.

### <a id="W-5.2"></a>W-5.2 Variant A: install the delegation with an EIP-7702 authorization

`step: 5` · `kind: rule` · `status: derived` · `variant: A` · `checkable: devnet`

- **Source:** [EIP-7851, Abstract](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#abstract)
- **Verify:** Existing EIP-7702 tooling; then W-1.1

In variant A the wallet first writes `0xef0100 || delegate` with an EIP-7702 authorization signed by the ECDSA key, pointing at the delegate that satisfies the requirements of this step.

**Detail**

- At this point the ECDSA key still has full authority, including over the delegation. Nothing is retired yet.

**How to check**

With existing EIP-7702 tooling, send the authorization. Expected: `eth_getCode(account)` is `0xef0100 || delegate`, and W-1.1 classifies it as ECDSA-enabled delegation.

### <a id="W-6.1"></a>W-6.1 Variant A: use the new key once before retiring the old one

`step: 6` · `kind: rule` · `status: proposed` · `variant: A` · `checkable: devnet`

- **Source:** none
- **Verify:** Devnet: the wallet refuses to retire before such a transaction is included
- **Linked:** [R-3](risks.md#R-3), [R-9](risks.md#R-9)

In variant A, the wallet retires the ECDSA key only after a frame transaction approved by the new key alone has been included on that chain.

**Detail**

- This is the last reversible point. Until `SETSELFDELEGATE` runs, the ECDSA key can still replace the delegation.

**How to check**

On the devnet, try to retire the key on an account that has never sent a transaction signed by the new key. Expected: the wallet refuses and asks for one first.

### <a id="W-6.2"></a>W-6.2 Variant B: prove the new key inside the migration transaction

`step: 6` · `kind: rule` · `status: eip` · `variant: B` · `checkable: devnet`

- **Source:** [EIP-8141, Example 1c: Moving an account without code to a wallet](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#example-1c-moving-an-account-without-code-to-a-wallet)
- **Verify:** Official tests `test_default_code.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip7851_code_controlled_delegation
- **Linked:** [R-3](risks.md#R-3), [G-6](gaps.md#G-6)

In variant B, the migration transaction carries a proof of the new key, sets `ATOMIC_BATCH_FLAG` on the set-delegate frame, and follows it with a `SENDER` frame that calls the wallet's setup.

**Source text**

> "The sender should set `ATOMIC_BATCH_FLAG` on the frame and follow it with a call to the account."

The frame table is Example 1c of the EIP.

**Detail**

| Frame | Mode | Flags | Target | Data |
|---|---|---|---|---|
| 0 | PROOF | none | `SECP256K1_VERIFIER` | sender signature |
| 1 | PROOF | none | `LEANSPHINCS_VERIFIER` | new key, public key, signature |
| 2 | VERIFY | `APPROVE_EXECUTION_AND_PAYMENT` | null (sender) | empty |
| 3 | SENDER | `ATOMIC_BATCH_FLAG` | null (sender) | `SET_DELEGATE_SELECTOR || delegate` |
| 4 | SENDER | none | null (sender) | call that sets up the wallet |

- Frame 4 already runs the wallet. It tests the claim of frame 1 with `HASCLAIM` and stores the key.
- Frames 3 and 4 are an atomic batch: if frame 4 fails, the delegation of frame 3 is undone and ECDSA stays on.
- Without the batch, a failed or missing setup leaves the account ECDSA-disabled with a wallet that holds no key.

**How to check**

On the devnet, a migration whose setup frame reverts leaves the account's code empty.

### <a id="W-6.3"></a>W-6.3 One pending frame transaction per account

`step: 6` · `kind: rule` · `status: derived` · `variant: both` · `checkable: devnet`

- **Source:** [EIP-8141, Acceptance Algorithm](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#acceptance-algorithm)
- **Verify:** Devnet: submit two frame transactions with consecutive nonces
- **Linked:** [R-11](risks.md#R-11), [G-4](gaps.md#G-4)

The wallet keeps at most one frame transaction pending per account in the public mempool and replaces it only with the same nonce and higher fees.

**Detail**

- A replacement raises both `max_fee` and `max_priority_fee_per_gas` by the node's minimum increment; 10% is the conventional default.
- Several actions go into one transaction as separate frames (64 frames at most).
- This is relay policy, not consensus.

**How to check**

On the devnet, submit two frame transactions from one account with consecutive nonces. Expected: the node keeps the first and rejects the second. Resubmit the first with the same nonce and both fee fields raised by 10%. Expected: it replaces the pending one. The wallet's interface never offers a second send while one is pending.

### <a id="W-7.1"></a>W-7.1 Variant A: retire the key with SETSELFDELEGATE from the account's own code

`step: 7` · `kind: rule` · `status: eip` · `variant: A` · `checkable: devnet`

- **Source:** [EIP-7851, SETSELFDELEGATE](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#setselfdelegate)
- **Verify:** Official tests `test_setselfdelegate.py` and `test_migration.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip7851_code_controlled_delegation
- **Linked:** [Q-1](open-questions.md#Q-1), [Q-9](open-questions.md#Q-9)

In variant A the account's delegate executes `SETSELFDELEGATE(delegate)` in a `SENDER` frame, which writes `0xef0101 || delegate` when that frame ends.

**Source text**

The behaviour below restates the section: the halting conditions, the deferred write and the gas parameters.

**Detail**

- Opcode `0xA7`, provisional. Cost 100 gas, plus 9,000 when the indicator changes.
- It halts in a static context (so never in a `VERIFY` frame), when the account's raw code is not a 23-byte `0xef0100` or `0xef0101` indicator, and when `delegate` is zero.
- It ends the call frame, like `RETURN`.
- The write is deferred to the end of the top-level frame. Until then every observer still sees the previous indicator, and calls to the account still run the previous delegate.
- It is banned in the validation prefix by the public mempool rules.
- EIP-7851 blocks the key for transactions and EIP-7702 authorizations; with EIP-8151 active the same write makes `ecRecover` return nothing for the account.

**How to check**

After the transaction, `eth_getCode` returns `0xef0101 || delegate`, a type 2 transaction from the account is rejected, and `ecrecover` of a signature of the old key returns empty output.

### <a id="W-7.2"></a>W-7.2 Variant B: retire the key with the set-delegate operation

`step: 7` · `kind: rule` · `status: eip` · `variant: B` · `checkable: devnet`

- **Source:** [EIP-8141, Set-delegate operation](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#set-delegate-operation)
- **Verify:** Official tests `test_default_code.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip7851_code_controlled_delegation
- **Linked:** [G-6](gaps.md#G-6)

In variant B a `SENDER` frame targeting the sender carries exactly `0xca5eb5e1 || delegate` (24 bytes), in a transaction that proves the claim `(SECP256K1_VERIFIER, sender, sig_hash)`.

**Source text**

The behaviour below restates the five steps of the set-delegate operation.

**Detail**

- The data is not ABI-encoded: 4-byte selector, then the 20-byte address.
- Charges: 9,000 execution gas, and `23 * 1,530` = 35,190 state gas. If the sender account does not exist yet, a further `120 * 1,530` = 183,600 state gas.
- A zero delegate or any other data length reverts the frame.
- The write is made when the frame ends, so the next frame already runs the delegate.
- Use it with the frame layout of W-6.2.

**How to check**

After the transaction, `eth_getCode` returns `0xef0101 || delegate` for an account that had no code before.

### <a id="W-7.3"></a>W-7.3 Confirm the result on chain before telling the user

`step: 7` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: devnet`

- **Source:** none
- **Verify:** Devnet
- **Linked:** [R-3](risks.md#R-3)

The wallet reports the migration as done only after re-reading the account: its code is `0xef0101 || delegate` with the expected delegate, and the key the delegate stores is the expected `keccak256(pk)`.

**How to check**

On the devnet, make the migration's setup frame fail (variant B) or stop before `SETSELFDELEGATE` (variant A). Expected: the wallet does not show the account as migrated. After a successful run, `eth_getCode(account)` is `0xef0101 || delegate` and the delegate's stored key equals `keccak256(pk)`.

### <a id="W-8.1"></a>W-8.1 Stop producing ECDSA signatures for messages

`step: 8` · `kind: rule` · `status: derived` · `variant: both` · `checkable: devnet`

- **Source:** [EIP-8151, Modified `ecRecover` Behavior](https://github.com/ethereum/EIPs/blob/78597b80/EIPS/eip-8151.md#modified-ecrecover-behavior)
- **Verify:** Official tests `test_account_code.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8151_account_code_restricted_ecrecover
- **Linked:** [Q-5](open-questions.md#Q-5), [Q-6](open-questions.md#Q-6)

For a migrated account the wallet does not answer `personal_sign`, typed-data or permit requests with a plain ECDSA signature, unless its delegate vouches for that signature in the transaction that uses it (C-5.8). Otherwise it returns a signature its delegate accepts through `isValidSignature` (C-5.6).

**Detail**

- `ecRecover` returns the recovered address only if that account's raw code is empty or exactly a `0xef0100` indicator. For a `0xef0101` account it returns empty output unless the account vouches for that exact input.
- The cited section defines the precompile. What a wallet returns to an app is our reading, and how a migrated account signs messages is open ([Q-5](open-questions.md#Q-5)).
- A contract that calls `ecrecover` on the user's signature therefore rejects it, the same way it rejects an invalid signature.

**How to check**

A permit signed with the old key for a migrated account is rejected on the devnet.

### <a id="W-8.2"></a>W-8.2 Rotate the delegate with the same care as the migration

`step: 8` · `kind: rule` · `status: eip` · `variant: both` · `checkable: local`

- **Source:** [EIP-7851, Security Considerations](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#security-considerations)
- **Verify:** Local network: rotate, and call the account in the same frame
- **Linked:** [R-2](risks.md#R-2)

A later change of delegate goes through the checks of W-5.1 and the confirmation of W-3.1, and the wallet treats the previous delegate as active until the top-level frame ends.

**Source text**

> "A wallet that replaces a compromised delegate must treat the previous delegate as active until then."

**Detail**

- A wallet that replaces a compromised delegate cannot assume the old one is gone within the same frame.
- To test a new delegate first, the wallet can run its code with `DELEGATECALL`; this does not show that the delegate can run for the account.

**How to check**

On a local network, rotate the delegate and, in the same frame, call the account again. Expected: the call still runs the previous delegate. The wallet asks for the confirmation of W-3.1 before rotating.

### <a id="W-9.1"></a>W-9.1 Track the account per chain

`step: 9` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** none
- **Verify:** Interface review with an account migrated on one chain only
- **Linked:** [R-7](risks.md#R-7), [Q-10](open-questions.md#Q-10)

The wallet records the account's class separately on every chain and never labels the account as migrated as a whole.

**Detail**

- The write is made on one chain. On every other chain the same address is still controlled by the ECDSA key, until that chain supports the migration and the user runs it there.

**How to check**

Migrate an account on one network and open it on a second. Expected: the wallet shows it as migrated on the first and as controlled by the old key on the second.

### <a id="W-9.2"></a>W-9.2 Repeat the path on each chain, with the delegate that exists there

`step: 9` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: no`

- **Source:** none
- **Verify:** Manual, on two networks
- **Linked:** [R-2](risks.md#R-2)

On each further chain the wallet runs the path again from step 1 and checks that the delegate address holds the same code on that chain before naming it.

**Detail**

- An address that holds the wallet's code on one chain can be empty, or hold other code, on another.

**How to check**

Nothing to check against yet: no second chain supports the path ([Q-10](open-questions.md#Q-10)). The unit test: with the delegate address empty on the second chain, the wallet refuses to name it there.

### <a id="W-9.3"></a>W-9.3 Know which parts of the scope a chain runs before proposing migration there

`step: 9` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: no`

- **Source:** none
- **Verify:** Interface review against a chain list with mixed support
- **Linked:** [R-13](risks.md#R-13), [R-14](risks.md#R-14), [Q-10](open-questions.md#Q-10)

For each chain the wallet records separately whether it runs EIP-8141, EIP-7851 and EIP-8151, and states on that chain only what the supported set retires.

**Detail**

| Chain runs | What the wallet may say there |
|---|---|
| EIP-7702 only | Delegated. The old key still controls the account. |
| EIP-7851, no EIP-8151 | The old key no longer sends transactions. It still signs for contracts. |
| EIP-7851 and EIP-8151, no EIP-8141 | Retired, if the delegate verified the new key in contract code ([C-9.1](#C-9.1)). |
| All three | Retired. |

**How to check**

Nothing to check against yet: no second chain supports any subset ([Q-10](open-questions.md#Q-10)). The unit test: with a chain marked as running EIP-7851 without EIP-8151, the wallet does not show the old key as retired for signatures.

## <a id="smart-contract"></a>Smart contract (the wallet's delegate code)

| Id | Requirement | Step | Status | Checkable |
|---|---|---|---|---|
| [C-5.1](#C-5.1) | Approve only on a check that binds every sender frame | 5 | eip | local |
| [C-5.2](#C-5.2) | Set the key in a setup call that only the account can make | 5 | eip | local |
| [C-5.3](#C-5.3) | Authorize without the account's own ECDSA key | 5 | eip | review |
| [C-5.4](#C-5.4) | Keep validation inside the public mempool rules | 5 | derived | local |
| [C-5.5](#C-5.5) | Do not accept the old key after migration | 5 | derived | review |
| [C-5.6](#C-5.6) | Answer isValidSignature with the new key | 5 | proposed | local |
| [C-5.7](#C-5.7) | Keep a path to SETSELFDELEGATE, or say the delegate is permanent | 5 | derived | review |
| [C-5.8](#C-5.8) | If the delegate vouches, vouch for one checked signature | 5 | eip | local |
| [C-9.1](#C-9.1) | Verify the new key in contract code where frame claims do not exist | 9 | proposed | local |

### <a id="C-5.1"></a>C-5.1 Approve only on a check that binds every sender frame

`step: 5` · `kind: rule` · `status: eip` · `variant: both` · `checkable: local`

- **Source:** [EIP-8141, Execution Approval Authorizes All Subsequent Sender Frames](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#execution-approval-authorizes-all-subsequent-sender-frames)
- **Verify:** Official tests `test_hasclaim.py` and `test_approval_edges.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions
- **Linked:** [G-5](gaps.md#G-5), [G-9](gaps.md#G-9)

The delegate's validation code grants `APPROVE_EXECUTION` only after a check that binds the approval to every `SENDER` frame of the transaction. For the account's main key that check is `HASCLAIM(LEANSPHINCS_VERIFIER, stored_key, TXPARAM(0x08)) == 1`.

**Source text**

> "Custom validation contracts that grant `APPROVE_EXECUTION` should verify against the canonical signature hash, or otherwise constrain every subsequent `SENDER` frame, before approving."

**Detail**

```text
require(HASCLAIM(LEANSPHINCS_VERIFIER, stored_key, TXPARAM(0x08)))   // canonical signature hash
APPROVE(0, 0, scope)                                                  // offset, length, scope; scope allowed by frame.flags
```

- `stored_key` is `keccak256(pk)`, kept in the account's storage.
- `TXPARAM(0x08)` is the canonical signature hash. It covers the full frame list.
- An approval based on a proof over an explicit `msg` authorizes an open-ended list of `SENDER` frames: anyone can reuse it with other frames.
- The `verifier` operand is the constant address, never a value taken from calldata.
- Another authorization (a session key, a second factor) is allowed if it constrains every subsequent `SENDER` frame itself.

**How to check**

A transaction whose proof frame signs an explicit `msg` is not approved. A transaction with a valid claim for another key is not approved.

### <a id="C-5.2"></a>C-5.2 Set the key in a setup call that only the account can make

`step: 5` · `kind: rule` · `status: eip` · `variant: both` · `checkable: local`

- **Source:** [EIP-8141, Accounts After Set-delegate](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate)
- **Verify:** Local network: run the setup with a wrong claim, from another caller, and twice
- **Linked:** [R-3](risks.md#R-3), [G-5](gaps.md#G-5), [Q-13](open-questions.md#Q-13)

The delegate stores the account's key in a setup call, after testing a claim for that key, accepts that call only from the account itself, and fails every other call until the key is set.

**Source text**

> "A wallet that is meant to be delegated to should store the account's key in that call after testing a claim for it, should accept the call only from the account itself, and should fail every other call until the key is set. It should not rely on storage that an earlier delegation of the account left behind. It should also not require a secp256k1 signature of the account in that call, through `ecRecover` or through a claim"

The EIP says this of the call that follows a set-delegate operation (variant B).

**Detail**

- It does not rely on storage that an earlier delegation of the account left behind.
- It does not require a secp256k1 signature of the account in that call, through `ecRecover` or through a claim: the account is ECDSA-disabled by then.
- A delegation copies no storage, and the protocol does not check that the wallet is set up.
- In variant A the setup call cannot run in the EIP-7702 transaction that installs the delegation: `HASCLAIM` halts outside a frame transaction. It runs in a later frame transaction, while the ECDSA key is still active. How the delegate authorizes that first transaction is not specified ([Q-13](open-questions.md#Q-13)).

**How to check**

Three calls on a local network, each expected to fail: setup from a caller other than the account; any other function before setup; setup in a transaction with no valid claim for the key. Then a fourth, expected to fail: setup a second time.

### <a id="C-5.3"></a>C-5.3 Authorize without the account's own ECDSA key

`step: 5` · `kind: rule` · `status: eip` · `variant: both` · `checkable: review`

- **Source:** [EIP-7851, Security Considerations](https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#security-considerations)
- **Verify:** Code review, then replay on a local network with the account migrated
- **Linked:** [R-1](risks.md#R-1)

The delegate can authorize spending without relying on the delegating account's protocol-level ECDSA authority.

**Source text**

> "Wallets should refuse to execute `SETSELFDELEGATE` unless the proposed delegate can authorize spending without relying on the delegating account's protocol-level ECDSA authority."

**Detail**

- A delegate that authorizes only when `ecrecover(...) == address(this)` stops authorizing anything once the account is migrated and EIP-8151 is active.
- The EIP's wording: wallets should refuse to execute `SETSELFDELEGATE` unless the proposed delegate can authorize spending this way.

**How to check**

With the account migrated on a local network, a transaction authorized by the new key executes, and every entry point of the delegate has been tried.

### <a id="C-5.4"></a>C-5.4 Keep validation inside the public mempool rules

`step: 5` · `kind: rule` · `status: derived` · `variant: both` · `checkable: local`

- **Source:** [EIP-8141, Validation Trace Rules](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#validation-trace-rules)
- **Verify:** No checker exists; trace the validation prefix on a local node
- **Linked:** [R-11](risks.md#R-11), [G-4](gaps.md#G-4), [Q-7](open-questions.md#Q-7)

The delegate's validation code, together with its proof frames, fits the public mempool's limits and trace rules.

**Detail**

- The `limits.execution` of the validation prefix, proof frames included, sum to at most `MAX_VERIFY_GAS` = 100,000. A leanSPHINCS proof takes 21,200 of it.
- `limits.state` across the prefix sum to at most 500,000.
- No banned opcode: among them `GASPRICE`, `TIMESTAMP`, `NUMBER`, `BALANCE`, `SELFBALANCE`, `SSTORE`, `CREATE`, `CREATE2`, `SELFDESTRUCT`, `SETSELFDELEGATE`, and `GAS` unless immediately followed by a call.
- `SLOAD` only on the sender's own storage. No state write.
- No `CALL*` or `EXTCODE*` to an address that holds an EIP-7702 delegation or holds no code.
- The frame shape is one of four: `self_verify`; `deploy, self_verify`; `only_verify, pay`; `deploy, only_verify, pay`; each after any number of proof frames. No `VERIFY` frame after it.
- These are relay rules, not consensus. A transaction outside them is valid but is not propagated publicly.

**How to check**

No checker exists ([G-4](gaps.md#G-4)). On a local node, trace the validation prefix of a real transaction of the wallet and compare each rule by hand: gas used against 100,000, every opcode against the banned list, every storage read against the sender's address.

### <a id="C-5.5"></a>C-5.5 Do not accept the old key after migration

`step: 5` · `kind: rule` · `status: derived` · `variant: both` · `checkable: review`

- **Source:** [EIP-8141, Accounts After Set-delegate](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate)
- **Verify:** Local network: send a transaction carrying only a secp256k1 proof for the account
- **Linked:** [R-7](risks.md#R-7), [Q-11](open-questions.md#Q-11)

After migration the delegate accepts neither a secp256k1 claim for the account nor an `ecRecover` result for it as authorization.

**Detail**

- The EIP states the fact, not a duty: "`HASCLAIM`, as specified here, does not look at the account's code. A contract that tests a secp256k1 claim for the account [...] keeps accepting the key."
- `HASCLAIM` does not look at the account's code. A claim `(SECP256K1_VERIFIER, account, hash)` still holds for a migrated account whenever the old key signed.
- The protection of EIP-8151 covers `ecRecover` only.

**How to check**

Read every authorization path of the delegate: none accepts `HASCLAIM(SECP256K1_VERIFIER, account, ...)` or `ecrecover(...) == account` once the key is set. On a local network, a transaction for a migrated account carrying only a secp256k1 proof is not approved.

### <a id="C-5.6"></a>C-5.6 Answer isValidSignature with the new key

`step: 5` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: local`

- **Source:** pq-chain-analysis patterns PQ-2 and PQ-3
- **Verify:** Local network: call `isValidSignature` with a signature of the new key
- **Linked:** [Q-5](open-questions.md#Q-5)

The delegate implements `isValidSignature(bytes32,bytes)` (ERC-1271) and returns the magic value for a signature made with the account's post-quantum key, at its full length.

**Detail**

- Apps that check account code first, then ERC-1271, keep working for a migrated account only if the wallet answers.
- A leanSPHINCS signature with its public key is 5,682 bytes. A verifier in EVM code costs up to 82,952 gas (lean-sphincs README).
- How the signature is verified inside the call is not specified by any EIP.

**How to check**

On a local network, call `isValidSignature(hash, signature)` on a migrated account with a signature of the new key. Expected: the ERC-1271 magic value `0x1626ba7e`. With a wrong signature: any other value or a revert.

### <a id="C-5.7"></a>C-5.7 Keep a path to SETSELFDELEGATE, or say the delegate is permanent

`step: 5` · `kind: rule` · `status: derived` · `variant: both` · `checkable: review`

- **Source:** [EIP-8141, Accounts After Set-delegate](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate)
- **Verify:** Code review and a rotation on a local network
- **Linked:** [R-2](risks.md#R-2), [G-9](gaps.md#G-9)

A delegate that is meant to be replaceable can reach `SETSELFDELEGATE`, in its own code or in code it runs through `DELEGATECALL`. A wallet that chooses a delegate without it says so to the user: that code is then permanent.

**Detail**

- The EIP states the consequence: "A wallet that cannot reach `SETSELFDELEGATE`, in its own code or in code it runs through `DELEGATECALL` or `CALLCODE`, keeps its delegate for good."
- A permanent delegate is a legitimate design. What it gives up is any later fix.

**How to check**

Read the delegate: either a function reaches `SETSELFDELEGATE`, or the wallet's documentation says the delegate is permanent. On a local network, rotate to a second delegate and confirm the code changes.

### <a id="C-5.8"></a>C-5.8 If the delegate vouches, vouch for one checked signature

`step: 5` · `kind: rule` · `status: eip` · `variant: both` · `checkable: local`

- **Source:** [EIP-8151, Vouching](https://github.com/ethereum/EIPs/blob/78597b80/EIPS/eip-8151.md#vouching)
- **Verify:** Official tests `test_vouched_signatures.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8151_account_code_restricted_ecrecover
- **Linked:** [Q-6](open-questions.md#Q-6)

A delegate that vouches for an `ecRecover` call does so only after checking an authorization that covers its own address and the full input, and clears the slot after the call it was meant for.

**Source text**

> "An account should vouch only after it has checked an authorization that covers its own address and the full input, and it should treat code that can write its transient storage, including code it runs through `DELEGATECALL`, as able to sign for it."

> "An account should clear the slot after the call it was meant for."

**Detail**

```python
VOUCH_PREFIX = keccak256(b"EIP-8151 vouch")
slot = keccak256(VOUCH_PREFIX + hash + v + r + s)   # in the account's own transient storage
```

- `hash`, `v`, `r` and `s` are the four 32-byte words recovery used. The slot covers all of them: a vouch holds for one signature, not for every signature over the same hash.
- A vouch lasts as long as the transient storage: to the end of the transaction, or to the end of the frame in a frame transaction.
- While the slot is non-zero, every call of `ecRecover` with that input returns the account's address, whoever makes it.
- A vouch exists only where the account's code has run first. In a `VERIFY` frame, or in a call simulated on its own, there is none.
- Code that can write the account's transient storage, including code run through `DELEGATECALL`, can sign for it.
- Vouching is optional. A delegate that never vouches simply has no ECDSA signatures accepted by contracts.

**How to check**

Official tests `test_vouched_signatures.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8151_account_code_restricted_ecrecover

### <a id="C-9.1"></a>C-9.1 Verify the new key in contract code where frame claims do not exist

`step: 9` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: local`

- **Source:** none
- **Verify:** Local network: migrate with one type 4 transaction and read the stored key (localnet/other_chains_flow.py, X2, X3, X6)
- **Linked:** [R-14](risks.md#R-14), [Q-14](open-questions.md#Q-14)

A delegate used on a chain without EIP-8141 stores the post-quantum key only after verifying a leanSPHINCS signature of that key in its own code, and executes `SETSELFDELEGATE` only once a key is stored.

**Detail**

- `HASCLAIM` has nothing to read outside a frame transaction. A delegate that relies on it cannot prove a key there.
- Run on 2026-12-15, on a local chain and on hegota-devnet-0, with the Solidity verifier of ethereum/lean-sphincs (11,535 bytes) and a test delegate that calls it: the migration used 377,952 gas.
- Deploying that verifier used 17,966,699 gas, almost all of it state gas. The transaction carried a limit of 25,000,000 and both nodes accepted it, above the 16,777,216 cap of EIP-7825; a block gas limit under 18 million refuses it.
- The same code path serves `isValidSignature` ([C-5.6](#C-5.6)).

**How to check**

On a local chain, send one type 4 transaction that installs the delegation and calls the setup and retire functions with a leanSPHINCS signature. Expected: code is `0xef0101 || delegate` and the key slot holds `keccak256(pk)`. Then repeat with an invalid signature. Expected: the call reverts and no key is stored. The authorization of the type 4 transaction still applies, so the code reads `0xef0100 || delegate`: delegated, with the old key still in control.

## <a id="hardware-signer"></a>Hardware signer

| Id | Requirement | Step | Status | Checkable |
|---|---|---|---|---|
| [H-4.1](#H-4.1) | Generate, hold and sign with the leanSPHINCS key on the device | 4 | proposed | no |

### <a id="H-4.1"></a>H-4.1 Generate, hold and sign with the leanSPHINCS key on the device

`step: 4` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: no`

- **Source:** ethereum/lean-sphincs README (key, message and signature sizes)
- **Verify:** No public test exists; measure on the device
- **Linked:** [G-7](gaps.md#G-7), [Q-4](open-questions.md#Q-4)

A hardware signer generates and holds the 32-byte secret seed, exports the 36-byte public key, signs a 36-byte message and returns a 5,646-byte signature, after showing the user what is being signed.

**Detail**

- The message the device signs for a transaction is the 32-byte canonical signature hash followed by four zero bytes. The device cannot show the frames from the hash alone; the host has to send them and the device recompute the hash.
- Signing time, memory use and how the signature count is kept on the device are not specified anywhere.

**How to check**

Nothing public to check against yet. On a device: generate a key, export the public key, sign the 36-byte message, verify the signature with the reference implementation, and record signing time.

## <a id="tooling"></a>Tooling (libraries, RPC, simulation)

| Id | Requirement | Step | Status | Checkable |
|---|---|---|---|---|
| [T-6.1](#T-6.1) | Encode the type 0x06 payload exactly | 6 | eip | vectors |
| [T-6.2](#T-6.2) | Compute the signature hash with proofs elided | 6 | eip | vectors |
| [T-6.3](#T-6.3) | Compute the transaction hash from the signature hash and the proofs | 6 | eip | vectors |
| [T-6.4](#T-6.4) | Read frame receipts and derive the transaction status | 6 | eip | devnet |
| [T-6.5](#T-6.5) | Give each proof frame exactly the gas its verifier needs | 6 | eip | local |

### <a id="T-6.1"></a>T-6.1 Encode the type 0x06 payload exactly

`step: 6` · `kind: rule` · `status: eip` · `variant: both` · `checkable: vectors`

- **Source:** [EIP-8141, Constraints](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#constraints)
- **Verify:** Vectors `transaction_hash_vectors.json` and tests `test_static_validity.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions
- **Linked:** [R-12](risks.md#R-12), [G-3](gaps.md#G-3)

The library encodes a frame transaction as the type byte `0x06` followed by the RLP payload below, and rejects a transaction that breaks a static constraint.

**Source text**

The encoding and the constraints below restate the section's `Payload Encoding` block and its `Constraints` code. Nothing is added.

**Detail**

```
[chain_id, nonce_keys, nonce, sender, frames, fees, blob_versioned_hashes]
frames = [[mode, flags, target, limits, value, data], ...]
limits = [execution, state]
fees   = [max_fee, max_priority_fee_per_gas]
```

- `nonce_keys` is the empty list. `sender` is 20 bytes. Between 1 and 64 frames.
- Proof frames come first. A proof frame has `flags`, `value` and `limits.state` equal to zero, and `data` of at least 64 bytes with a non-zero first word.
- `value` is non-zero only on a `SENDER` frame.
- A frame that may approve execution has a null target or `tx.sender` as target.
- `max_fee` is a total in wei covering execution, state and blob gas, not a price per gas.

**How to check**

The library reproduces every vector of the file byte for byte.

### <a id="T-6.2"></a>T-6.2 Compute the signature hash with proofs elided

`step: 6` · `kind: rule` · `status: eip` · `variant: both` · `checkable: vectors`

- **Source:** [EIP-8141, Signature Hash](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#signature-hash)
- **Verify:** Vectors `transaction_hash_vectors.json` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions
- **Linked:** [G-3](gaps.md#G-3), [Q-2](open-questions.md#Q-2)

The signature hash is `keccak(0x06 || rlp(tx'))`, where `tx'` is the transaction with the `data` of every proof frame replaced by the list `[claim, len(proof)]`.

**Source text**

> "Before computing the hash, a signer must therefore know the byte length of every proof, including its own."

The formula restates `compute_sig_hash`.

**Detail**

- `claim` is the first 64 bytes of the frame's data (`key || msg`); `len(proof)` is an unsigned integer.
- The signer therefore knows the length of every proof before signing: 5,682 bytes for leanSPHINCS, 65 for secp256k1.
- A proof frame with a zero `msg` claims a signature over this hash. That is what a wallet signs.

**How to check**

The library reproduces the signature hash of every vector.

### <a id="T-6.3"></a>T-6.3 Compute the transaction hash from the signature hash and the proofs

`step: 6` · `kind: rule` · `status: eip` · `variant: both` · `checkable: vectors`

- **Source:** [EIP-8141, Transaction Hash](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#transaction-hash)
- **Verify:** Vectors `transaction_hash_vectors.json` and tests `test_transaction_hash.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions
- **Linked:** [G-3](gaps.md#G-3), [Q-2](open-questions.md#Q-2)

The identifying hash is `keccak(0x06 || rlp([sig_hash, witness_hash]))`, with `witness_hash = keccak(keccak(proof_0) || keccak(proof_1) || ...)` over the proof frames in order.

**Source text**

The formula restates `compute_tx_hash` of the section.

**Detail**

- JSON-RPC uses this hash for submission, lookup and the `transactionHash` of receipts and logs.
- With no proof frame, `witness_hash` is `keccak("")`.
- The hash changes if a relayer replaces a proof with another valid proof of the same claim and length. `TXPARAM(0x08)` returns the signature hash, not this one.

**How to check**

The library reproduces the transaction hash of every vector.

### <a id="T-6.4"></a>T-6.4 Read frame receipts and derive the transaction status

`step: 6` · `kind: rule` · `status: eip` · `variant: both` · `checkable: devnet`

- **Source:** [EIP-8141, Receipt Encoding](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#receipt-encoding)
- **Verify:** Devnet: fetch the receipt of a transaction with a reverted frame
- **Linked:** [G-3](gaps.md#G-3), [G-8](gaps.md#G-8)

The library decodes the receipt as `[cumulative_gas_used, payer, [[status, [execution, state], logs], ...]]` and derives a transaction-level status, since the receipt holds none.

**Source text**

> "The `ReceiptPayload` carries no transaction-level status: the only statuses it holds are the per-frame ones. An interface that has to present a single status for the transaction therefore derives it, rather than reading it from the receipt."

**Detail**

- How the single status is derived is not fixed by the EIP. The RPC definitions in progress ([G-8](gaps.md#G-8)) include a derived `status`; until they are merged, a library states its rule.
- A status of 1 does not mean the frame had an effect. When a later frame of the same atomic batch fails, the batch is rolled back, and the EIP keeps the earlier frames' status: "Executed frame receipts retain their execution status and execution gas used, with empty logs and zero state gas used." Seen on a local chain on 2026-12-14.
- Frame status `0x2` marks a frame skipped because its atomic batch failed.
- `payer` is the account that paid the fees.

**How to check**

On the devnet, fetch the receipt of a transaction with one reverted frame and one skipped frame. Expected: the library returns the payer, a status per frame (including `0x2`), and its derived transaction status.

### <a id="T-6.5"></a>T-6.5 Give each proof frame exactly the gas its verifier needs

`step: 6` · `kind: rule` · `status: eip` · `variant: both` · `checkable: local`

- **Source:** [EIP-8141, Gas Accounting](https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#gas-accounting)
- **Verify:** Local chain: a proof frame with one gas less is rejected
- **Linked:** [R-11](risks.md#R-11), [G-8](gaps.md#G-8)

The library sets the `limits.execution` of a proof frame for a protocol verifier to the verifier's cost plus 100: 3,100 for `SECP256K1_VERIFIER`, 21,300 for `LEANSPHINCS_VERIFIER`.

**Source text**

The settlement code of the section carries the rule as a comment:

> "A proof frame is charged its full limit, so its usage does not depend on the proof."

The verifier costs (3,000 and 21,200) are in the Protocol Verifiers table. That the frame also needs 100 for its entry is what we measured, on one client.

**Detail**

- A larger limit is paid in full: the frame is charged its limit, not what the verifier used.
- A smaller limit makes the transaction invalid.
- Proof frames count toward the 100,000 gas the public mempool allows the validation prefix, so a loose limit also eats that budget.
- For a transaction whose data is dominated by a leanSPHINCS proof, the total is set by the 64 gas per byte floor, so the overpayment may not show in the total. It still counts against the mempool budget.

**How to check**

On a local chain, send a transfer with a secp256k1 proof frame limited to 3,100: included. Send the same with 3,099: rejected with "proof frame cannot cover its verifier". Repeat with 21,300 and 21,299 for leanSPHINCS. Run on go-ethereum `hegota-devnet-0` on 2026-12-14.

## <a id="apps"></a>Apps

| Id | Requirement | Step | Status | Checkable |
|---|---|---|---|---|
| [A-2.1](#A-2.1) | Offer a path that does not need the user's ECDSA signature | 2 | proposed | review |
| [A-8.1](#A-8.1) | Check account code first, then ask the account | 8 | proposed | review |
| [A-8.2](#A-8.2) | Budget the new ecrecover price | 8 | derived | review |
| [A-8.3](#A-8.3) | Recognise a migrated account wherever a delegated one is recognised | 8 | proposed | review |

### <a id="A-2.1"></a>A-2.1 Offer a path that does not need the user's ECDSA signature

`step: 2` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** pq-chain-analysis patterns PQ-16 and PQ-21
- **Verify:** Code review: every function that moves or unlocks a user's funds
- **Linked:** [R-4](risks.md#R-4)

For every action that moves or unlocks a user's funds, the app offers a path a migrated account can take: a direct call from the account, or a contract signature.

**Detail**

- Example: `approve` beside `permit`; a direct `withdraw` beside a signed withdrawal.
- An immutable contract whose only exit checks `ecrecover(...) == user` cannot be fixed. Its users have to leave before they migrate, and the app's interface should say so.

**How to check**

List every function that moves or unlocks a user's funds. For each, name the path a migrated account takes. A function with no such path is a finding.

### <a id="A-8.1"></a>A-8.1 Check account code first, then ask the account

`step: 8` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** pq-chain-analysis patterns PQ-2 and PQ-3
- **Verify:** Code review of every signature check; local network with a migrated account

When an app verifies a user's signature, it checks whether the signer has code first and, if so, calls `isValidSignature` with the whole signature, whatever its length.

**Detail**

- Trying `ecrecover` first fails for a migrated account and, in some contracts, never reaches the ERC-1271 branch.
- Passing only 65 bytes (`r`, `s`, `v`) to ERC-1271 cannot carry a post-quantum signature.

**How to check**

Read every signature check: the code-length test comes before any `ecrecover`, and the bytes passed to `isValidSignature` are the whole signature. On a local network, a migrated account's contract signature is accepted.

### <a id="A-8.2"></a>A-8.2 Budget the new ecrecover price

`step: 8` · `kind: rule` · `status: derived` · `variant: both` · `checkable: review`

- **Source:** [EIP-8151, Gas Cost](https://github.com/ethereum/EIPs/blob/78597b80/EIPS/eip-8151.md#gas-cost)
- **Verify:** Official tests `test_gas.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8151_account_code_restricted_ecrecover
- **Linked:** [Q-12](open-questions.md#Q-12)

Every call to `ecrecover` is given at least 6,100 gas for a cold recovered address and 3,200 for a warm one.

**Detail**

- 3,000 base, plus 3,000 (cold) or 100 (warm) to access the recovered account, plus 100 to read its code.
- This applies from the fork, for every account, migrated or not. It is listed on this path because wallets and apps meet it on the same day.
- A call that forwards a fixed 3,000 gas runs out of gas whenever recovery succeeds. This applies from the fork, for every account, migrated or not.
- Off-chain gas limits computed before the fork may be too low.

**How to check**

Today, by reading the code: search every call to address `0x01` and every signature library for a fixed gas amount. On the devnet: a transaction through the app's signature check succeeds with a cold signer.

### <a id="A-8.3"></a>A-8.3 Recognise a migrated account wherever a delegated one is recognised

`step: 8` · `kind: rule` · `status: proposed` · `variant: both` · `checkable: review`

- **Source:** Our own run (localnet/prefix_flow.py, D1 to D5)
- **Verify:** Code review: every place that tests an account's code for the prefix `0xef0100`
- **Linked:** [R-15](risks.md#R-15)

Code that treats a caller or a signer as a user's account when its code is an EIP-7702 delegation (`0xef0100 || address`) treats the EIP-7851 form (`0xef0101 || address`) the same way.

**Detail**

- Both are 23 bytes. They differ in the third byte.
- A test on `msg.sender == tx.origin` is not affected: under EIP-8141 a migrated account that sends its own frame transaction is the origin.
- An immutable contract cannot add the second prefix. Its users have to call it directly.

**How to check**

Search the code for `ef0100` and for a code length of 23. For each test found, name what happens to a caller whose code starts with `0xef0101`. A caller that is refused, or handled as a contract, is a finding.

