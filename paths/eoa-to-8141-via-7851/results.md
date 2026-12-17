# What we ran

What a user holds in real contracts and what migration does to it, then the flow to test an implementation against, with the result of our own runs. Scripts are in [`localnet/`](../../localnet/README.md).

## <a id="stakes"></a>What the user holds

The question a user asks is not "does this signature feature still work" but "do I keep what I have". This section lists the ways an account holds value in contracts, and what happens to each when the account migrates. The test is the same for all: hold a stake, migrate, try to exit.

Each run uses the real contract: its code and the storage the call reads are copied from mainnet to the test chain, with our own keys as holder, owner or signer. Scripts are in [`localnet/`](../../localnet/README.md). Every check listed ran on hegota-devnet-0 on 2026-12-16, and on a local chain, with the same result.

| # | How the value is held | Run against | After migration | Checks |
|---|---|---|---|---|
| 1 | At the account's address: a token balance, shares, a deposit withdrawn by calling | USDC (Circle), 100 USDC held | **Kept.** Same address, moved with the new key. The old key can no longer move it | U1 to U7 |
| 2 | A signature feature, in a contract that asks accounts with code through ERC-1271 | USDC `permit`, Permit2 (Uniswap) | **Kept, with the new key**, if the wallet's code answers `isValidSignature`. About 400,000 to 490,000 gas | R2, R3 |
| 3 | A signature feature, `ecrecover` only | UNI token `permit` (Uniswap) | **The feature is lost.** The value is not: calling the contract directly still works | R1 |
| 3b | A signature feature that asks through ERC-1271 but only has room for 65 bytes | stETH `permit` (Lido) | **The feature is lost.** The contract does call the account, with the 65 bytes of an ECDSA signature; a leanSPHINCS signature is 5,646 | R4 |
| 4 | A signature given before migrating and not yet used: a permit, an order | UNI `permit` | **Void** from the moment the account migrates | P1, P2 |
| 5 | A smart wallet the account owns | Safe 1.4.1, one owner, then two owners | **Kept.** The owner's signature is refused; the owner calls the Safe itself with its new key. With two migrated owners, one approves the hash on chain and the other executes: two transactions, about 1,000,000 gas | G1 to G6 |
| 6 | A wallet with fixed signers, where a signer sends and another co-signs | BitGo-style 2 of 3 (`0x097511b9…`), 1 ETH | **Kept while one signer has not migrated. Locked once all have.** A migrated signer can send, not co-sign | W1 to W6 |
| 6b | A wallet with fixed signers, where every approval is a signature | Ownbit 2 of 3 (`0xb7edb5d7…`), 1 ETH | **Locked at the second migration**, with one owner still on a plain account. A migrated owner has no way to act | O1 to O4 |
| 7 | An exit that needs the holder's own signature: an escrow dispute, an airdrop claim, a payment channel | CoordinationPaymentChannels (`0x2f06f0df…`), two keepers with 0.01 WETH staked each | **Locked.** The plain keeper withdraws; the migrated one is refused on both exits (`ECDSA: invalid signature`), and the coordinator cannot start one for it | Y1 to Y3 |
| 8 | A contract that gives `ecrecover` a fixed amount of gas | Our own verifier only (E2) | **Breaks for everyone on fork day**, migrated or not | E2 |
| 9 | A call sent with a gas limit that was just enough | Not run | Expected: fails until the sender raises the limit | |
| 10 | A contract that pays the account with `transfer` or `send` (2,300 gas) | WETH `withdraw` | **Depends on the wallet's code.** It now runs on every payment: if it only returns, unwrapping works; if it writes storage, unwrapping fails and the WETH can only leave as a token | H1 to H3 |
| 11 | A contract that pays out only to a caller without code | FoMo3D Long `withdraw`, our account in the place of a real player with 13.49 ETH of winnings | **Locked.** The plain account is paid; the migrated one is refused for having code. No signature is involved, so this holds with or without EIP-8151 | N1 to N3 |
| 12 | A contract that treats a caller as an account only when it is the origin or its code starts with `0xef0100` | Optimism's L1StandardBridge and OptimismPortal | **Fine when the account sends its own frame transaction. Wrong when someone else submits** and the account's code makes the call: the bridge refuses the deposit, and the portal accepts it but credits the account's aliased address on the other chain. Comes from EIP-7851, with or without EIP-8151 | D1 to D5 |
| 13 | Receiving an ERC-721 or ERC-1155 token | Pudgy Penguins (ERC-721) and Parallel Alpha (ERC-1155), our account in the place of a real holder | **Depends on the wallet's code.** These contracts call a receiver function on any recipient with code. Without it, `safeTransferFrom` is refused, and an ERC-1155 token cannot be received at all; with it, both arrive. Holding and sending are not affected. Comes from having code, with or without EIP-8151 | T1 to T5 |

### Limits

- Only the storage a call reads is copied, at a new address. It is the real code, not a fork of mainnet. For row 11 the slots of a real player are rewritten to our address.
- The account's code is our test delegate, not a wallet's.
- Row 9 needs a real sender's gas limits. The largest fixed-gas contract known pays only on an oracle's proof, so row 8 has no real contract behind it yet. In row 7 the coordinator is our own key, written into the copy.
- Categories and examples are taken from [ethereum/pq-chain-analysis](https://github.com/ethereum/pq-chain-analysis), study `eip-8151-impact`.

### Check ids

| Ids | Script |
|---|---|
| U1 to U7 | `localnet/user_assets_flow.py` |
| R1 to R4 | `localnet/mainnet_contracts_flow.py` |
| G, W, O, H, N, Y, T, P | `localnet/stakes_flow.py` |
| D1 to D5 | `localnet/prefix_flow.py` |

## <a id="flow"></a>Test flow

A flow to test an implementation against: each transaction of the path, what the chain looks like before and after it, and the cases that must fail.

Three levels, by what you need:

| Level | Needs | What it shows |
|---|---|---|
| 1. Encoding | Nothing but your code | Your library builds the same bytes and signs the same hash as the reference |
| 2. Account state | An RPC endpoint | Where an account is on the path, and whether a delegate is safe to name |
| 3. End to end | A network that runs the Hegotá scope, a delegate contract, a leanSPHINCS signer | The migration itself, and the failure cases |

All three run today. Level 3 was run by us on 2026-12-14, for the checks that concern the chain, on a local single-node chain and on hegota-devnet-0. Scripts in [`localnet/`](../../localnet/README.md).

### Level 1: encoding fixtures

[`flow/variant-b.json`](flow/variant-b.json) and [`flow/variant-a.json`](flow/variant-a.json) hold every frame transaction of the two variants: each frame with its mode, flags, target, limits and data, the encoded transaction, and its signature hash.

```sh
python3 tools/flow.py --selftest   # the reference encoder reproduces the 5 official EIP-8141 vectors
python3 tools/flow.py --check      # the fixtures match what the reference produces
```

To test your library: build the same transaction from the `test_values` and the frames of a step, and compare.

| Compare | Expected |
|---|---|
| Your signature hash | Equal to `sigHash`. This is the value your signer signs. |
| Your encoding, with the same placeholder proofs | Equal to `rawTransaction_with_placeholder_proofs` |
| Your transaction hash, with the same placeholder proofs | Equal to `txHash_with_placeholder_proofs` |

What the fixtures are not:

- The proofs are zero bytes of the right length (65 for secp256k1, 5,682 for leanSPHINCS), not valid signatures. A node rejects these transactions as they are.
- Gas limits and fees are illustrative. Nodes cannot yet estimate them per frame ([G-8](../../gaps.md#G-8)).
- `setKey(bytes32)` and `retireEcdsa(address)` are example function names. Your delegate has its own.
- The chain id is 1. Rebuild with your network's id; the hashes change.

Requirements covered: [T-6.1](../../requirements.md#T-6.1), [T-6.2](../../requirements.md#T-6.2), [T-6.3](../../requirements.md#T-6.3), and the frame layouts of [W-6.2](../../requirements.md#W-6.2) and [W-7.2](../../requirements.md#W-7.2).

### Level 2: account state on a network

```sh
python3 tools/flow.py --rpc <URL> --account <address> --delegate <address>
```

It reads the account's code, classifies it ([W-1.1](../../requirements.md#W-1.1)), says which step comes next, and applies the delegate checks of [W-5.1](../../requirements.md#W-5.1) that can be made from outside (no code, itself delegated, the account itself, precompile range). It only reads.

Compare its answer with what your wallet shows for the same account.

### Level 3: end to end

#### Variant B, one transaction

| Step | Do | Expected |
|---|---|---|
| B0 | `eth_getCode(account)` | `0x` |
| B1 | Send the transaction of `flow/variant-b.json`, with real proofs | Included; five frame receipts with status 1 |
| B2 | `eth_getCode(account)` | `0xef0101 || delegate` |
| B3 | Read the key the delegate stores | `keccak256(pk)` |
| B4 | Send a frame transaction with a leanSPHINCS proof only | Included |

#### Variant A, staged

| Step | Do | Expected |
|---|---|---|
| A0 | `eth_getCode(account)` | `0x`, or `0xef0100 || earlier delegate` |
| A1 | Type 4 transaction with an authorization for the delegate | `eth_getCode(account)` is `0xef0100 || delegate` |
| A2 | Frame transaction: both proofs, verify, setup | Included; the delegate stores `keccak256(pk)`; code unchanged |
| A3 | Frame transaction: leanSPHINCS proof only, any action | Included |
| A4 | Frame transaction: leanSPHINCS proof, call that executes `SETSELFDELEGATE` | `eth_getCode(account)` is `0xef0101 || delegate` |

Step A2 rests on an open question ([Q-13](../../open-questions.md#Q-13)).

#### After migration, either variant

| # | Do | Expected | Requirement |
|---|---|---|---|
| M1 | Send a type 2 transaction signed by the old key | Rejected by the node | [W-1.2](../../requirements.md#W-1.2) |
| M2 | Put an EIP-7702 authorization signed by the old key in another account's type 4 transaction | Skipped; the account's code does not change | [W-1.2](../../requirements.md#W-1.2) |
| M3 | Call `ecrecover` in a contract with a signature of the old key | Empty output | [W-8.1](../../requirements.md#W-8.1) |
| M4 | Call a token's `permit` with a signature of the old key | Reverts | [W-8.1](../../requirements.md#W-8.1) |
| M5 | Call `isValidSignature` on the account with a signature of the new key | `0x1626ba7e` | [C-5.6](../../requirements.md#C-5.6) |
| M6 | Send a frame transaction carrying only a secp256k1 proof for the account | Not approved | [C-5.5](../../requirements.md#C-5.5) |
| M7 | Rotate to a second delegate | `eth_getCode(account)` is `0xef0101 || second delegate` | [W-8.2](../../requirements.md#W-8.2) |

#### EIP-8151 through a contract

A verifier contract that checks `ecrecover(...) == signer`, tested before and after the signer migrates: [`localnet/eip8151_flow.py`](../../localnet/eip8151_flow.py).

| # | Do | Expected | Requirement |
|---|---|---|---|
| E1, E3 | Verify the signature of a plain account, and of an EIP-7702 account | Accepted | [W-8.1](../../requirements.md#W-8.1) |
| E2 | Same, with the contract forwarding 3,000 gas to `ecrecover`; then 6,099; then 6,100 | Rejected; rejected; accepted | [A-8.2](../../requirements.md#A-8.2) |
| E4 | Verify the same signature after the signer migrated | Rejected | [W-8.1](../../requirements.md#W-8.1) |
| E5 | The migrated account vouches for that signature and calls the contract in one transaction | Accepted | [C-5.8](../../requirements.md#C-5.8) |
| E6 | Verify the signature again afterwards | Rejected | [C-5.8](../../requirements.md#C-5.8) |

#### Real contracts and what the user holds

USDC, Permit2, UNI, stETH, WETH, FoMo3D Long, a Safe and two fixed-signer wallets, copied from mainnet and tested with a plain and a migrated account: see [stakes.md](#stakes) (checks U, R, G, W, O, H, N, Y, T, D, P).

#### Message signatures

Run on a local chain and on hegota-devnet-0 on 2026-12-16 ([`localnet/message_flow.py`](../../localnet/message_flow.py)). Open question: [Q-5](../../open-questions.md#Q-5).

| # | Do | Result | Entry |
|---|---|---|---|
| S1 | Ask for a signature of a bare 32-byte value that is the signature hash of a transaction; check it with `isValidSignature`, then use it as the proof of that transaction | Accepted as a message, and the transaction is included. One leanSPHINCS signature serves both | [INV-14](wallet-guide.md#invariants) |
| S2 | After inclusion, pass the transaction's proof to `isValidSignature` with its signature hash | `0x1626ba7e`. Every transaction publishes one valid message signature | [C-5.6](../../requirements.md#C-5.6) |
| S2b | The same proof for the hash as `personal_sign` prefixes it | Refused | [W-8.1](../../requirements.md#W-8.1) |
| S3 | `eth_call` to `isValidSignature` on a delegate that reads a frame claim instead of verifying in code | Error: the frame instructions halt outside a frame transaction. An app that checks a login off chain cannot ask this account | [C-5.6](../../requirements.md#C-5.6) |

#### Contracts written by others

The account and the migrator of [argotorg/pq-contracts](https://github.com/argotorg/pq-contracts) at `60460fe`, deployed as published, in its classic Solidity, Fe and Core Solidity builds. Run on a local chain and on hegota-devnet-0 on 2026-12-16 ([`localnet/pq_contracts_flow.py`](../../localnet/pq_contracts_flow.py)).

| # | Do | Result |
|---|---|---|
| K1 | One type 4 transaction: delegate to their migrator, which stores the key and executes `SETSELFDELEGATE` | Migrated in all three builds, about 178,000 gas. The key is stored without being proved ([R-14](../../risks.md#R-14)) |
| K2 | A frame transaction signed by the new key | Approved by their account, all three builds |
| K3 | A frame transaction with only a secp256k1 proof of the old key | Not approved. The local node refuses it; the devnet accepts it and never includes it |
| K4 | The account holds 100 USDC, migrates, sends 40 | 60 and 40 |
| K5 | A USDC `permit` signed by the new key | Refused: this account has no `isValidSignature`. A wallet's account needs one ([C-5.6](../../requirements.md#C-5.6)) |

#### The public mempool rules, one by one

Each transaction is valid for consensus and breaks one relay rule of [C-5.4](../../requirements.md#C-5.4), from its own migrated account ([`localnet/mempool_flow.py`](../../localnet/mempool_flow.py)). Run on 2026-12-16. The local node is go-ethereum; the devnet's RPC is load-balanced and named itself Nimbus when asked.

| # | Rule broken | Local node | hegota-devnet-0 |
|---|---|---|---|
| V0 | None (control) | Included | Included |
| V1 | Execution limits of the validation prefix above 100,000 | Refused: prefix exceeds gas limit | Refused: prefix exceeds the node's limit |
| V2 | State limits of the validation prefix above 500,000 | Refused: prefix exceeds gas limit | Included |
| V3 | `TIMESTAMP` in validation code | Refused | Included |
| V4 | `NUMBER` in validation code | Refused: banned opcode | Included |
| V5 | `GAS` not followed by a call | Refused | Included |
| V6 | A call to a contract that reads its own storage | Refused: foreign storage read | Included |
| V7 | `EXTCODESIZE` of an address without code | Refused: empty nested target | Included |

The rules are relay rules, so inclusion on the devnet does not break consensus. It does mean a wallet cannot use the devnet to learn whether its validation code passes them: one client's node is the only checker today ([G-4](../../gaps.md#G-4), [O-12](../../observations.md#O-12)).

#### Chains that run only part of the scope

Another chain may run EIP-7702 and EIP-7851 without frame transactions, or EIP-7851 without EIP-8151. X1 to X5: [`localnet/other_chains_flow.py`](../../localnet/other_chains_flow.py). X6 and M5: [`localnet/contract_verified_flow.py`](../../localnet/contract_verified_flow.py).

| # | Do | Expected | Entry |
|---|---|---|---|
| X1 | A regular contract executes `SETSELFDELEGATE`, directly and through `DELEGATECALL` | Halts; its code does not change | [W-7.1](../../requirements.md#W-7.1) |
| X2 | No frame transaction: one type 4 transaction installs the delegation and calls the function that executes `SETSELFDELEGATE` | `eth_getCode(account)` is `0xef0101 || delegate` | [C-9.1](../../requirements.md#C-9.1) |
| X3 | Read the key stored after X2, with a delegate that takes its key from a frame claim | None: the account is retired with no key. Throwaway account only | [R-14](../../risks.md#R-14) |
| X4 | Two `SETSELFDELEGATE` calls in two frames of one transaction, naming two delegates | `eth_getCode(account)` is `0xef0101 || second delegate named` | [W-8.2](../../requirements.md#W-8.2) |
| X5 | Read the stored key after X4 | Unchanged | [W-8.2](../../requirements.md#W-8.2) |
| X6 | X2 with a delegate that verifies the leanSPHINCS signature in contract code before storing the key | Retired, with `keccak256(pk)` stored | [C-9.1](../../requirements.md#C-9.1) |
| X6b | Where frames exist, send a frame transaction from that account with a leanSPHINCS proof only | Included | [C-9.1](../../requirements.md#C-9.1) |
| X6c | X6 with an invalid signature | Reverts; no key stored; code is `0xef0100 || delegate`: delegated, not retired | [C-9.1](../../requirements.md#C-9.1) |
| X7 | On a chain with EIP-7851 and without EIP-8151: call a token's `permit` with a signature of the old key after migration | Accepted: the old key still signs for contracts there | [R-13](../../risks.md#R-13) |
| X8 | On a chain with EIP-7702 and without EIP-7851: send a type 4 transaction signed by the old key from the delegated account | Included: the old key cannot be retired there | [R-13](../../risks.md#R-13) |

#### Cases that must fail

Each is a risk turned into a test. Run them before the happy path counts for anything.

| # | Do | Expected | Risk |
|---|---|---|---|
| F1 | Variant B with a setup frame that reverts | Not migrated: `eth_getCode(account)` is still `0x` | [R-3](../../risks.md#R-3) |
| F2 | Variant B without `ATOMIC_BATCH_FLAG`, setup reverting | The wallet refuses to build it. If sent anyway, the account is retired with no key: do this on a throwaway account only | [R-3](../../risks.md#R-3) |
| F3 | Name a delegate with no code, a precompile, a delegated address, the account itself | The wallet refuses each | [R-2](../../risks.md#R-2) |
| F4 | Migrate onto a delegate that authorizes only `ecrecover(...) == address(this)` | The wallet refuses; on a throwaway account, the account can no longer act | [R-1](../../risks.md#R-1) |
| F5 | From a connected app, request a call to the account's own address with data `0xca5eb5e1 || any address` | The wallet refuses, or shows the migration confirmation; never an ordinary approval | [R-10](../../risks.md#R-10) |
| F6 | Call the setup function from another account, and a second time from the account | Both revert | [R-3](../../risks.md#R-3) |
| F7 | Submit a second frame transaction while one is pending | Rejected by the node unless it replaces the first with higher fees | [R-11](../../risks.md#R-11) |
| F8 | Send a transaction whose validation prefix declares more than 100,000 gas | Valid, but not relayed by a public node | [R-11](../../risks.md#R-11) |
| F9 | Migrate an account holding a position whose only exit checks its signature | The wallet flags it before the confirmation | [R-4](../../risks.md#R-4) |
| F10 | Open the migrated account on a second chain | The wallet shows the old key still in control there | [R-7](../../risks.md#R-7) |

### What level 3 needs

- **A network.** A local single-node chain is enough: see [localnet/README.md](../../localnet/README.md).
- **A delegate contract.** [`localnet/`](../../localnet/README.md) has a test delegate in raw assembly. No compiler supports the new instructions yet ([G-9](../../gaps.md#G-9), [G-5](../../gaps.md#G-5)), and a test delegate is not a wallet.
- **Real proofs.** The reference signer, `evm/sphincs.py` in [ethereum/lean-sphincs](https://github.com/ethereum/lean-sphincs), is enough for tests: about 20 seconds per signature. A wallet needs one in its own language ([G-7](../../gaps.md#G-7)).
- **Gas limits.** Set by hand until nodes estimate them ([G-8](../../gaps.md#G-8)); proof frames have exact values ([T-6.5](../../requirements.md#T-6.5)).

Which checks ran, on a local chain and on hegota-devnet-0: B0 to B4, A1 to A5, M1, M3, M5 to M7, E1 to E6, X1 to X6, F1 to F3, F6. Not run: the ones that test a wallet's interface (F4, F5, F9, F10), the mempool ones (F7, F8), M2, M4, and X7 and X8 (no such chain to run on).
