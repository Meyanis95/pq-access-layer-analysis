# Risks

One scenario where funds lock, funds are lost, a function is lost, the user is misled, or a transaction is stuck.

| Id | Title | Loss |
|---|---|---|
| [R-1](#R-1) | The delegate accepts only the account's own ECDSA key | funds-locked |
| [R-2](#R-2) | The delegate cannot run | funds-locked |
| [R-3](#R-3) | ECDSA is retired but the wallet holds no key | funds-locked |
| [R-4](#R-4) | A position can only be exited with the old signature | funds-locked |
| [R-5](#R-5) | The key is a signer somewhere else | function-lost |
| [R-6](#R-6) | Someone relied on a signature that stops counting | funds-lost |
| [R-7](#R-7) | The old key still works somewhere | funds-lost |
| [R-8](#R-8) | The key signs more than its limit | funds-lost |
| [R-9](#R-9) | The new key is lost | funds-locked |
| [R-10](#R-10) | The user is led to a delegate they do not control | funds-lost |
| [R-11](#R-11) | The transaction is valid but nobody relays it | transaction-stuck |
| [R-12](#R-12) | The stack is built against another revision | transaction-stuck |
| [R-13](#R-13) | A chain runs only part of the scope | funds-lost |
| [R-14](#R-14) | Migrated without frames, the new key was never proved | funds-locked |
| [R-15](#R-15) | A call relayed for a migrated account is treated as a contract's | funds-lost |

### <a id="R-1"></a>R-1 The delegate accepts only the account's own ECDSA key

`loss: funds-locked` · `steps: 5, 7`

- **Prevented by:** smart-contract, wallet-interface
- **Patterns:** PQ-20
- **Source:** EIP-7851, Security Considerations; pq-chain-analysis pattern PQ-20

**Scenario**

The account points at a delegate that authorizes an action only when a signature recovers to the account itself. The user migrates. With EIP-8151 active, `ecRecover` now returns nothing for the account, and the account can no longer send ECDSA transactions. The delegate authorizes nothing: the account can neither sign nor send, and everything it holds is locked.

pq-chain-analysis files this shape as pattern PQ-20.

**Prevention**

C-5.3: the delegate authorizes with a key that is not the account's ECDSA key. W-6.1 or W-6.2: the new key is shown to work before the old one is retired.

### <a id="R-2"></a>R-2 The delegate cannot run

`loss: funds-locked` · `steps: 5, 7, 8, 9`

- **Prevented by:** wallet-interface, smart-contract
- **Source:** EIP-7851, Security Considerations; EIP-8141, Accounts After Set-delegate

**Scenario**

The wallet names a delegate that is a precompile, is itself delegated, is the account itself, or holds no code. The protocol accepts any non-zero address. After the write no key can repair the delegation: the account can never act again, or cannot until code is deployed at that address.

The same happens on a second chain where the delegate address holds no code, and to a delegate that has no way to reach `SETSELFDELEGATE` when a bug needs fixing.

**Prevention**

W-5.1 before naming a delegate, W-9.2 on each chain, C-5.7 for later repair, W-8.2 for rotation.

### <a id="R-3"></a>R-3 ECDSA is retired but the wallet holds no key

`loss: funds-locked` · `steps: 5, 6, 7`

- **Prevented by:** wallet-interface, smart-contract
- **Source:** EIP-8141, Accounts After Set-delegate

**Scenario**

The delegation is written but the wallet's setup did not run, failed, or stored the wrong key. The account is ECDSA-disabled and its wallet has no key that can approve anything.

**Prevention**

W-6.2: set-delegate and setup in one atomic batch. C-5.2: setup only from the account, after testing a claim. W-6.1 for variant A. W-7.3: read the result back.

### <a id="R-4"></a>R-4 A position can only be exited with the old signature

`loss: funds-locked` · `steps: 2, 3`

- **Prevented by:** wallet-interface, apps
- **Patterns:** PQ-16, PQ-21
- **Source:** EIP-8141, Accounts After Set-delegate; pq-chain-analysis patterns PQ-16 and PQ-21

**Scenario**

The account holds funds in a contract whose exit checks `ecrecover(...) == user` and offers no direct call. After migration that check fails. If the contract is immutable, the funds stay there.

**Prevention**

W-2.1 finds it, W-3.5 shows it and blocks, A-2.1 removes it where the app can still change. The data source for W-2.1 does not exist yet: G-1.

### <a id="R-5"></a>R-5 The key is a signer somewhere else

`loss: function-lost` · `steps: 2, 3`

- **Prevented by:** wallet-interface, apps
- **Patterns:** PQ-17, PQ-19
- **Source:** pq-chain-analysis patterns PQ-17 and PQ-19

**Scenario**

The account's address is an owner of a multisig, a fixed signer of a custody wallet, an operator or a guardian. After migration its off-chain ECDSA confirmations stop verifying. Where the contract has fixed signers and no other way to confirm, the group loses a signer for good, and may fall below its threshold.

**Prevention**

W-2.3 lists the roles; the user rotates the role or confirms the alternative (on-chain approval, contract signature) before migrating.

### <a id="R-6"></a>R-6 Someone relied on a signature that stops counting

`loss: funds-lost` · `steps: 2`

- **Prevented by:** wallet-interface, apps
- **Patterns:** PQ-15
- **Source:** pq-chain-analysis pattern PQ-15

**Scenario**

Another party holds a message the account signed and acted on it: a payment voucher, a channel balance, an order already matched. The contract checks that signature later on chain. The account migrates in between, the check fails, and the other party loses.

**Prevention**

W-2.4 shows outstanding signatures. Contracts that check a signature after someone relied on it need a path that does not go through `ecRecover`.

### <a id="R-7"></a>R-7 The old key still works somewhere

`loss: funds-lost` · `steps: 2, 3, 5, 9`

- **Prevented by:** wallet-interface, smart-contract, apps
- **Source:** EIP-8141, Accounts After Set-delegate; EIP-8151, Application-Level ECDSA Verification

**Scenario**

The user believes the old key is retired everywhere. It is not:

- a contract that tests a secp256k1 claim with `HASCLAIM` still accepts it, including a canonical paymaster the account owns;
- a contract that verifies secp256k1 in its own code, without the precompile, still accepts it;
- on every other chain the same address is still controlled by it.

Whoever breaks the key keeps those powers.

**Prevention**

W-2.2, C-5.5, W-3.4, W-9.1.

### <a id="R-8"></a>R-8 The key signs more than its limit

`loss: funds-lost` · `steps: 4, 8`

- **Prevented by:** wallet-interface, hardware-signer
- **Source:** EIP-8141, leanSPHINCS Signature Limit

**Scenario**

A leanSPHINCS key is specified for a limited number of signatures. Each further signature beyond it weakens the key. The protocol does not count. A key restored on several devices, each with its own counter, passes the limit without any device noticing.

**Prevention**

W-4.2: one count per key across devices, and rotation before the limit.

### <a id="R-9"></a>R-9 The new key is lost

`loss: funds-locked` · `steps: 4, 6`

- **Prevented by:** wallet-interface, hardware-signer
- **Source:** Inference from EIP-7851: once ECDSA is disabled it can never be restored

**Scenario**

After migration the account is controlled through its wallet code alone. If that code accepts one key and the user loses it, nothing else can act for the account: the seed phrase of the old key no longer helps.

**Prevention**

W-4.3: a backup the user has verified before the old key is retired. A delegate may also accept a second key or a recovery path; that is a wallet design choice.

### <a id="R-10"></a>R-10 The user is led to a delegate they do not control

`loss: funds-lost` · `steps: 3, 5`

- **Prevented by:** wallet-interface
- **Source:** EIP-7851, Security Considerations

**Scenario**

A site or a message convinces the user to migrate to a delegate chosen by someone else, or to an address where someone else can later deploy code. The delegate fully controls the account, and the user's old key cannot take it back.

**Prevention**

W-3.3, W-3.6, W-5.1.

### <a id="R-11"></a>R-11 The transaction is valid but nobody relays it

`loss: transaction-stuck` · `steps: 5, 6`

- **Prevented by:** smart-contract, wallet-interface, tooling
- **Source:** EIP-8141, Mempool

**Scenario**

The wallet's validation needs more than 100,000 gas, uses a banned opcode, has a frame shape the public mempool does not recognise, or a second transaction is sent while one is pending. The transaction is valid by consensus rules but no public node propagates it. The user sees it pending forever.

**Prevention**

C-5.4, W-6.3. No tool checks the rules today: G-4.

### <a id="R-12"></a>R-12 The stack is built against another revision

`loss: transaction-stuck` · `steps: 6`

- **Prevented by:** tooling
- **Source:** hegota-devnet-0 spec (pins); library pull requests listed in G-3

**Scenario**

The frame transaction format changed several times in December 2026 (proof frames replaced the signature list, the P-256 verifier was removed, leanSPHINCS sizes changed). A library or testnet on an older revision produces transactions the devnet rejects, or accepts ones it would reject.

**Prevention**

T-6.1 to T-6.3 against the vectors of the pinned release. `localnet/README.md` names the network to test on.

### <a id="R-13"></a>R-13 A chain runs only part of the scope

`loss: funds-lost` · `steps: 2, 3, 9`

- **Prevented by:** wallet-interface
- **Source:** EIP-7851 and EIP-8151 are separate changes; a chain can adopt one without the other

**Scenario**

The wallet treats "migrated" as one state on every chain. A chain other than Ethereum runs a subset:

- **EIP-7851 without EIP-8151.** The account reads `0xef0101 || delegate` and the old key can no longer send transactions, but every contract that checks `ecrecover` still accepts its signatures: permits, signed orders, multisig confirmations.
- **EIP-7702 without EIP-7851.** The account can be delegated but the old key cannot be retired. It can replace the delegation or send transactions at any time.

The user is told the old key is retired. Whoever breaks it still moves the funds it can sign for on that chain.

**Prevention**

W-9.3, W-9.1.

### <a id="R-14"></a>R-14 Migrated without frames, the new key was never proved

`loss: funds-locked` · `steps: 6, 7, 9`

- **Prevented by:** wallet-interface, smart-contract
- **Source:** Our own run on a local chain (localnet/other_chains_flow.py, X2 and X3)

**Scenario**

On a chain without frame transactions, the wallet migrates in one EIP-7702 transaction: it installs the delegation and calls the function that executes `SETSELFDELEGATE`. The transaction succeeds and the old key is retired.

The delegate was written for Ethereum and takes its key from a frame claim (`HASCLAIM`). No claim exists outside a frame transaction, so no key was stored. The account is retired with no key that controls it.

Reproduced locally: the transaction used 67,665 gas, the code reads `0xef0101 || delegate`, the key slot is empty.

**Prevention**

C-9.1, W-9.3. With a delegate that verifies the signature in contract code, the same transaction ends with the key stored (377,952 gas). Same outcome as [R-3](#R-3), reached by another road.

### <a id="R-15"></a>R-15 A call relayed for a migrated account is treated as a contract's

`loss: funds-lost` · `steps: 8`

- **Prevented by:** apps, wallet-interface
- **Source:** Our own run on hegota-devnet-0 and a local chain (localnet/prefix_flow.py, D1 to D5), against Optimism's L1StandardBridge and OptimismPortal copied from mainnet

**Scenario**

Some contracts treat their caller as a user's account in two cases only: the caller is the transaction's origin, or its code is 23 bytes starting with `0xef0100`. A migrated account's code starts with `0xef0101`. When the account sends its own frame transaction it is the origin and nothing changes. When someone else submits (a relayer, an ERC-4337 bundler, a sponsor calling into the account) and the account's code makes the call, the contract takes it for a contract.

Reproduced: the same account, called by a third party, deposits through the bridge and through the portal while it is delegated (`0xef0100`). After it migrates, the bridge refuses the deposit, and the portal accepts it and credits, on the other chain, the account's aliased address instead of the account.

The registry of pq-chain-analysis counted 1,847 contract codes that hold this prefix and left them out of its scope.

**Prevention**

A-8.3 on the contract's side. Until contracts change, a wallet sends such calls in the account's own frame transaction and never through a relay.
