# Observations

One thing an analysis of a real stack showed. No team is named when it describes a failure.

| Id | Title | Kind |
|---|---|---|
| [O-1](#O-1) | A delegate that authorizes only the account's own key | failed-scenario |
| [O-2](#O-2) | Delegation detected by the 0xef0100 prefix only | failed-scenario |
| [O-3](#O-3) | A signer interface with ECDSA methods only | missing-tool |
| [O-4](#O-4) | Message verification already asks the account first | works |
| [O-5](#O-5) | Community libraries built against an earlier format | failed-scenario |
| [O-6](#O-6) | Both variants run end to end on a local chain | works |
| [O-7](#O-7) | A retired account with no key stored still obeys the old key | failed-scenario |
| [O-8](#O-8) | A failed deployment still gives an address, with no code | failed-scenario |
| [O-9](#O-9) | Clients return frame receipts in different shapes | unclear-requirement |
| [O-10](#O-10) | A transaction that can never be valid is pooled by one client and refused by another | failed-scenario |
| [O-11](#O-11) | Through a contract, EIP-8151 behaves as written, vouching included | works |
| [O-12](#O-12) | A network includes transactions that break the public mempool rules | unclear-requirement |

### <a id="O-1"></a>O-1 A delegate that authorizes only the account's own key

`date: 2026-12-10` · `domain: smart-contract` · `kind: failed-scenario`

- **Leads to:** [C-5.3](requirements.md#C-5.3), [R-1](risks.md#R-1)

**Observed**

Static read of an EIP-7702 delegate. The account's own address is the privileged key, and every entry point recovers the signer with `ecrecover`. The contract also has a mode that accepts a contract as signer.

**Consequence**

An account that migrates on this delegate as it is deployed would lock itself. The contract-signer mode is a possible way out without a new account contract. Not confirmed by execution.

### <a id="O-2"></a>O-2 Delegation detected by the 0xef0100 prefix only

`date: 2026-12-10` · `domain: wallet-interface` · `kind: failed-scenario`

- **Leads to:** [W-1.1](requirements.md#W-1.1), [G-2](gaps.md#G-2)

**Observed**

Static read of a wallet's account-state code: it tests whether the account's code starts with `0xef0100`.

**Consequence**

A migrated account (`0xef0101`) would be read as not delegated. Led to the four-class table of W-1.1.

### <a id="O-3"></a>O-3 A signer interface with ECDSA methods only

`date: 2026-12-10` · `domain: wallet-interface` · `kind: missing-tool`

- **Leads to:** [G-3](gaps.md#G-3), [G-7](gaps.md#G-7)

**Observed**

Static read of a wallet's signer interface: every signing method it defines signs with secp256k1, and none takes a frame transaction.

**Consequence**

Supporting the path means a new method for frame transactions and a new key type, both waiting on libraries.

### <a id="O-4"></a>O-4 Message verification already asks the account first

`date: 2026-12-10` · `domain: apps` · `kind: works`

- **Leads to:** [A-8.1](requirements.md#A-8.1)

**Observed**

Static read of a signature-verification helper: it asks the signer's code first and falls back to `ecrecover` only for an account without code.

**Consequence**

This order keeps working for a migrated account. Nothing to change.

### <a id="O-5"></a>O-5 Community libraries built against an earlier format

`date: 2026-12-10` · `domain: tooling` · `kind: failed-scenario`

- **Leads to:** [R-12](risks.md#R-12), [G-3](gaps.md#G-3)

**Observed**

Community libraries for frame transactions implemented the signature-list format not the proof frames of hegota-devnet-0.

**Consequence**

A team that picks a library by name tests against the wrong revision. Led to R-12.

### <a id="O-6"></a>O-6 Both variants run end to end on a local chain

`date: 2026-12-14` · `domain: tooling` · `kind: works`

- **Leads to:** [W-6.2](requirements.md#W-6.2), [W-7.1](requirements.md#W-7.1), [W-7.2](requirements.md#W-7.2), [W-8.1](requirements.md#W-8.1), [T-6.5](requirements.md#T-6.5)

**Observed**

Our own run: one execution client in developer mode, a test delegate written for the run, and the reference leanSPHINCS signer. Variant B in one transaction, variant A in four, rotation, and the checks after migration all behaved as the requirements say. 24 of 24 checks. Script: `localnet/run_flow.py`.

**Consequence**

The path is implementable on at least one client today. The requirements it exercised are confirmed by execution on that client. It also produced the exact proof-frame limits, now a requirement.

### <a id="O-7"></a>O-7 A retired account with no key stored still obeys the old key

`date: 2026-12-14` · `domain: smart-contract` · `kind: failed-scenario`

- **Leads to:** [Q-13](open-questions.md#Q-13), [C-5.5](requirements.md#C-5.5), [R-3](risks.md#R-3)

**Observed**

Our own run, with our test delegate. The delegate accepts the account's own secp256k1 claim while it holds no key, so that the first key can be stored. An account was migrated without the atomic batch and its setup failed: code `0xef0101 || delegate`, no key stored. A transaction carrying only the old key's proof was then approved and executed.

**Consequence**

The account reads as migrated on chain, legacy transactions are rejected and `ecrecover` returns nothing for it, yet the old key still controls it through frame transactions. A bootstrap path trades a bricked account for one that is silently not post-quantum. A wallet has to check the stored key, not the code prefix, before telling the user the account is migrated.

### <a id="O-8"></a>O-8 A failed deployment still gives an address, with no code

`date: 2026-12-14` · `domain: tooling` · `kind: failed-scenario`

- **Leads to:** [W-5.1](requirements.md#W-5.1), [R-2](risks.md#R-2)

**Observed**

Our own run. A contract deployment sent with 200,000 gas failed (status 0): deploying now costs far more than before, 433,312 gas for a 146-byte contract. The receipt still carried a contract address. That address, which held no code, was then named as delegate, and the protocol accepted the migration.

**Consequence**

The account can never act again. A script or wallet that takes the address from a deployment receipt without checking the status and the code bricks the account. This is the check of W-5.1, met in practice on the first attempt.

### <a id="O-9"></a>O-9 Clients return frame receipts in different shapes

`date: 2026-12-14` · `domain: tooling` · `kind: unclear-requirement`

- **Leads to:** [T-6.4](requirements.md#T-6.4), [G-8](gaps.md#G-8)

**Observed**

Our own run on hegota-devnet-0. The same receipt was fetched 14 times through the load-balanced RPC. Twelve answers gave each frame receipt the fields `status`, `gasUsed`, `stateGasUsed`, `logs`; two also gave `executionGasUsed`, and added `blobGasPrice` and `blobGasUsed` at the top level. A third shape, in which a frame's `gasUsed` is not a hex string, broke our script once and was not captured.

**Consequence**

A library or explorer written against one client fails against another. The RPC definitions for frame transactions are still an open pull request. Until they are merged, a reader of receipts has to accept every shape, and cannot tell from `gasUsed` alone whether it means execution gas or the total.

### <a id="O-10"></a>O-10 A transaction that can never be valid is pooled by one client and refused by another

`date: 2026-12-14` · `domain: tooling` · `kind: failed-scenario`

- **Leads to:** [R-11](risks.md#R-11), [W-1.2](requirements.md#W-1.2), [W-6.3](requirements.md#W-6.3)

**Observed**

Our own runs. Two transactions were submitted to a local go-ethereum node and to hegota-devnet-0: a frame transaction from an account whose delegate holds no code, and a legacy transaction signed by a retired key. The local node refused both at submission, with a reason. A devnet node accepted both, returned a hash, and never included them. Asked ten times, the devnet RPC reported the first as pending five times and unknown five times.

**Consequence**

The user sees a transaction pending forever, and which behaviour they get depends on the node their wallet talks to. EIP-7851 says pools must reject the second kind. A wallet cannot rely on the node's answer at submission: it has to check validity itself before sending, and has to treat a hash as a promise of nothing.

### <a id="O-11"></a>O-11 Through a contract, EIP-8151 behaves as written, vouching included

`date: 2026-12-14` · `domain: apps` · `kind: works`

- **Leads to:** [A-8.2](requirements.md#A-8.2), [W-8.1](requirements.md#W-8.1), [C-5.8](requirements.md#C-5.8)

**Observed**

Our own run, on a local chain and on hegota-devnet-0. A verifier contract that accepts a request when `ecrecover` returns the expected signer accepted a plain account and an EIP-7702 account, rejected the same account's signature after it migrated, and accepted it again only inside a transaction in which the account's own code had vouched for that signature. With a fixed 3,000 gas for the `ecrecover` call it rejected every signer; the call needs 6,100 for a signer not yet touched. Script: `localnet/eip8151_flow.py`.

**Consequence**

The three effects apps have to plan for are confirmed by execution on the devnet: the fixed-gas break on fork day, the loss of the signature on migration, and vouching as a way out limited to the account's own transaction. A relayed signature, the common way permits are used, cannot be vouched.

### <a id="O-12"></a>O-12 A network includes transactions that break the public mempool rules

`date: 2026-12-16` · `domain: tooling` · `kind: unclear-requirement`

- **Leads to:** [C-5.4](requirements.md#C-5.4), [G-4](gaps.md#G-4), [Q-7](open-questions.md#Q-7)

**Observed**

Our own run (localnet/mempool_flow.py). Seven frame transactions, each valid for consensus and each breaking one rule of EIP-8141's Validation Trace Rules, were sent to a local go-ethereum node and to hegota-devnet-0, with one control. The local node refused all seven at submission and named the rule. The devnet refused one (execution limits of the validation prefix above 100,000) and included the other six: state limits above 500,000, `TIMESTAMP`, `NUMBER`, `GAS` not followed by a call, a storage read outside the sender, and `EXTCODESIZE` of an address without code. The devnet's RPC is load-balanced; asked for its client it answered Nimbus.

**Consequence**

A wallet team that tests its validation code on the devnet learns nothing about these rules: code that would not be relayed on a public network is included there. Today the only way to check is to submit to a node of the one client that enforces them and read its error string.

