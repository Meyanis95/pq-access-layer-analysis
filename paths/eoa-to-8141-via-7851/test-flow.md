# Test flow

A flow to test an implementation against: each transaction of the path, what the chain looks like before and after it, and the cases that must fail.

Three levels, by what you need:

| Level | Needs | What it shows |
|---|---|---|
| 1. Encoding | Nothing but your code | Your library builds the same bytes and signs the same hash as the reference |
| 2. Account state | An RPC endpoint | Where an account is on the path, and whether a delegate is safe to name |
| 3. End to end | A network that runs the Hegotá scope, a delegate contract, a leanSPHINCS signer | The migration itself, and the failure cases |

All three run today. Level 3 was run by us on 2026-12-14, for the checks that concern the chain, on a local single-node chain and on hegota-devnet-0. Scripts in [`localnet/`](../../localnet/README.md).

## Level 1: encoding fixtures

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
- Gas limits and fees are illustrative. Nodes cannot yet estimate them per frame ([G-8](../../gaps/G-8.md)).
- `setKey(bytes32)` and `retireEcdsa(address)` are example function names. Your delegate has its own.
- The chain id is 1. Rebuild with your network's id; the hashes change.

Requirements covered: [T-6.1](../../requirements/T-6.1.md), [T-6.2](../../requirements/T-6.2.md), [T-6.3](../../requirements/T-6.3.md), and the frame layouts of [W-6.2](../../requirements/W-6.2.md) and [W-7.2](../../requirements/W-7.2.md).

## Level 2: account state on a network

```sh
python3 tools/flow.py --rpc <URL> --account <address> --delegate <address>
```

It reads the account's code, classifies it ([W-1.1](../../requirements/W-1.1.md)), says which step comes next, and applies the delegate checks of [W-5.1](../../requirements/W-5.1.md) that can be made from outside (no code, itself delegated, the account itself, precompile range). It only reads.

Compare its answer with what your wallet shows for the same account.

## Level 3: end to end

### Variant B, one transaction

| Step | Do | Expected |
|---|---|---|
| B0 | `eth_getCode(account)` | `0x` |
| B1 | Send the transaction of `flow/variant-b.json`, with real proofs | Included; five frame receipts with status 1 |
| B2 | `eth_getCode(account)` | `0xef0101 || delegate` |
| B3 | Read the key the delegate stores | `keccak256(pk)` |
| B4 | Send a frame transaction with a leanSPHINCS proof only | Included |

### Variant A, staged

| Step | Do | Expected |
|---|---|---|
| A0 | `eth_getCode(account)` | `0x`, or `0xef0100 || earlier delegate` |
| A1 | Type 4 transaction with an authorization for the delegate | `eth_getCode(account)` is `0xef0100 || delegate` |
| A2 | Frame transaction: both proofs, verify, setup | Included; the delegate stores `keccak256(pk)`; code unchanged |
| A3 | Frame transaction: leanSPHINCS proof only, any action | Included |
| A4 | Frame transaction: leanSPHINCS proof, call that executes `SETSELFDELEGATE` | `eth_getCode(account)` is `0xef0101 || delegate` |

Step A2 rests on an open question ([Q-13](../../open-questions/Q-13.md)).

### After migration, either variant

| # | Do | Expected | Requirement |
|---|---|---|---|
| M1 | Send a type 2 transaction signed by the old key | Rejected by the node | [W-1.2](../../requirements/W-1.2.md) |
| M2 | Put an EIP-7702 authorization signed by the old key in another account's type 4 transaction | Skipped; the account's code does not change | [W-1.2](../../requirements/W-1.2.md) |
| M3 | Call `ecrecover` in a contract with a signature of the old key | Empty output | [W-8.1](../../requirements/W-8.1.md) |
| M4 | Call a token's `permit` with a signature of the old key | Reverts | [W-8.1](../../requirements/W-8.1.md) |
| M5 | Call `isValidSignature` on the account with a signature of the new key | `0x1626ba7e` | [C-5.6](../../requirements/C-5.6.md) |
| M6 | Send a frame transaction carrying only a secp256k1 proof for the account | Not approved | [C-5.5](../../requirements/C-5.5.md) |
| M7 | Rotate to a second delegate | `eth_getCode(account)` is `0xef0101 || second delegate` | [W-8.2](../../requirements/W-8.2.md) |

### EIP-8151 through a contract

A verifier contract that checks `ecrecover(...) == signer`, tested before and after the signer migrates: [`localnet/eip8151_flow.py`](../../localnet/eip8151_flow.py).

| # | Do | Expected | Requirement |
|---|---|---|---|
| E1, E3 | Verify the signature of a plain account, and of an EIP-7702 account | Accepted | [W-8.1](../../requirements/W-8.1.md) |
| E2 | Same, with the contract forwarding 3,000 gas to `ecrecover`; then 6,099; then 6,100 | Rejected; rejected; accepted | [A-8.2](../../requirements/A-8.2.md) |
| E4 | Verify the same signature after the signer migrated | Rejected | [W-8.1](../../requirements/W-8.1.md) |
| E5 | The migrated account vouches for that signature and calls the contract in one transaction | Accepted | [C-5.8](../../requirements/C-5.8.md) |
| E6 | Verify the signature again afterwards | Rejected | [C-5.8](../../requirements/C-5.8.md) |

### Real contracts and what the user holds

USDC, Permit2, UNI, stETH, WETH, FoMo3D Long, a Safe and two fixed-signer wallets, copied from mainnet and tested with a plain and a migrated account: see [stakes.md](stakes.md) (checks U, R, G, W, O, H, F, P).

### Chains that run only part of the scope

Another chain may run EIP-7702 and EIP-7851 without frame transactions, or EIP-7851 without EIP-8151. X1 to X5: [`localnet/other_chains_flow.py`](../../localnet/other_chains_flow.py). X6 and M5: [`localnet/contract_verified_flow.py`](../../localnet/contract_verified_flow.py).

| # | Do | Expected | Entry |
|---|---|---|---|
| X1 | A regular contract executes `SETSELFDELEGATE`, directly and through `DELEGATECALL` | Halts; its code does not change | [W-7.1](../../requirements/W-7.1.md) |
| X2 | No frame transaction: one type 4 transaction installs the delegation and calls the function that executes `SETSELFDELEGATE` | `eth_getCode(account)` is `0xef0101 || delegate` | [C-9.1](../../requirements/C-9.1.md) |
| X3 | Read the key stored after X2, with a delegate that takes its key from a frame claim | None: the account is retired with no key. Throwaway account only | [R-14](../../risks/R-14.md) |
| X4 | Two `SETSELFDELEGATE` calls in two frames of one transaction, naming two delegates | `eth_getCode(account)` is `0xef0101 || second delegate named` | [W-8.2](../../requirements/W-8.2.md) |
| X5 | Read the stored key after X4 | Unchanged | [W-8.2](../../requirements/W-8.2.md) |
| X6 | X2 with a delegate that verifies the leanSPHINCS signature in contract code before storing the key | Retired, with `keccak256(pk)` stored | [C-9.1](../../requirements/C-9.1.md) |
| X6b | Where frames exist, send a frame transaction from that account with a leanSPHINCS proof only | Included | [C-9.1](../../requirements/C-9.1.md) |
| X6c | X6 with an invalid signature | Reverts; no key stored; code is `0xef0100 || delegate`: delegated, not retired | [C-9.1](../../requirements/C-9.1.md) |
| X7 | On a chain with EIP-7851 and without EIP-8151: call a token's `permit` with a signature of the old key after migration | Accepted: the old key still signs for contracts there | [R-13](../../risks/R-13.md) |
| X8 | On a chain with EIP-7702 and without EIP-7851: send a type 4 transaction signed by the old key from the delegated account | Included: the old key cannot be retired there | [R-13](../../risks/R-13.md) |

### Cases that must fail

Each is a risk turned into a test. Run them before the happy path counts for anything.

| # | Do | Expected | Risk |
|---|---|---|---|
| F1 | Variant B with a setup frame that reverts | Not migrated: `eth_getCode(account)` is still `0x` | [R-3](../../risks/R-3.md) |
| F2 | Variant B without `ATOMIC_BATCH_FLAG`, setup reverting | The wallet refuses to build it. If sent anyway, the account is retired with no key: do this on a throwaway account only | [R-3](../../risks/R-3.md) |
| F3 | Name a delegate with no code, a precompile, a delegated address, the account itself | The wallet refuses each | [R-2](../../risks/R-2.md) |
| F4 | Migrate onto a delegate that authorizes only `ecrecover(...) == address(this)` | The wallet refuses; on a throwaway account, the account can no longer act | [R-1](../../risks/R-1.md) |
| F5 | From a connected app, request a call to the account's own address with data `0xca5eb5e1 || any address` | The wallet refuses, or shows the migration confirmation; never an ordinary approval | [R-10](../../risks/R-10.md) |
| F6 | Call the setup function from another account, and a second time from the account | Both revert | [R-3](../../risks/R-3.md) |
| F7 | Submit a second frame transaction while one is pending | Rejected by the node unless it replaces the first with higher fees | [R-11](../../risks/R-11.md) |
| F8 | Send a transaction whose validation prefix declares more than 100,000 gas | Valid, but not relayed by a public node | [R-11](../../risks/R-11.md) |
| F9 | Migrate an account holding a position whose only exit checks its signature | The wallet flags it before the confirmation | [R-4](../../risks/R-4.md) |
| F10 | Open the migrated account on a second chain | The wallet shows the old key still in control there | [R-7](../../risks/R-7.md) |

## What level 3 needs

- **A network.** A local single-node chain is enough: see [localnet/README.md](../../localnet/README.md).
- **A delegate contract.** [`localnet/`](../../localnet/README.md) has a test delegate in raw assembly. No compiler supports the new instructions yet ([G-9](../../gaps/G-9.md), [G-5](../../gaps/G-5.md)), and a test delegate is not a wallet.
- **Real proofs.** The reference signer, `evm/sphincs.py` in [ethereum/lean-sphincs](https://github.com/ethereum/lean-sphincs), is enough for tests: about 20 seconds per signature. A wallet needs one in its own language ([G-7](../../gaps/G-7.md)).
- **Gas limits.** Set by hand until nodes estimate them ([G-8](../../gaps/G-8.md)); proof frames have exact values ([T-6.5](../../requirements/T-6.5.md)).

Which checks ran, on a local chain and on hegota-devnet-0: B0 to B4, A1 to A5, M1, M3, M5 to M7, E1 to E6, X1 to X6, F1 to F3, F6. Not run: the ones that test a wallet's interface (F4, F5, F9, F10), the mempool ones (F7, F8), M2, M4, and X7 and X8 (no such chain to run on).
