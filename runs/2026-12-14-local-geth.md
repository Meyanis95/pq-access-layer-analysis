# Run of 2026-12-14: the test flow on a local single-node chain

The first time the path was executed. One client, one machine, one day.

| | |
|---|---|
| Client | go-ethereum, branch `hegota-devnet-0`, commit `8baec94e`, developer mode (Bogota active from block 0) |
| Chain | Local, chain id 1337, one node, blocks on demand |
| Scripts | [`localnet/run_flow.py`](../localnet/run_flow.py), with the test delegate of [`localnet/lib.py`](../localnet/lib.py) |
| leanSPHINCS | Reference signer of ethereum/lean-sphincs at `e03316df` |
| Result | 24 of 24 checks as expected |

Ids are those of the [test flow](../paths/eoa-to-8141-via-7851/test-flow.md).

## Variant B, one transaction

| Id | Check | Result |
|---|---|---|
| B0 | Plain account: no code, `ecrecover` returns its address | As expected |
| B1 | Migration transaction, five frames (two proofs, verify, set-delegate, setup) | Included; all five frames status 1 |
| B2 | Account code | `0xef0101 || delegate` |
| B3 | Key stored by the delegate | `keccak256(pk)` |
| B4 | Transfer with a leanSPHINCS proof only | Included |

## Variant A, staged

| Id | Check | Result |
|---|---|---|
| A1 | Type 4 transaction with an EIP-7702 authorization | Code is `0xef0100 || delegate` |
| A1b | `ecrecover` while the delegation is ECDSA-enabled | Still returns the address |
| A2 | Frame transaction: both proofs, verify, setup | Included; key stored |
| A2b | A transaction with only the old key's proof, once the key is stored | Not approved |
| A3 | Transaction with a leanSPHINCS proof only | Included |
| A4 | Call that executes `SETSELFDELEGATE` | Code is `0xef0101 || delegate` |
| A5 | `ecrecover` after retirement | Empty output |

## After migration

| Id | Check | Result |
|---|---|---|
| M1 | Legacy transaction signed by the old key | Rejected: "sender not an eoa" |
| M3 | `ecrecover` of a signature of the old key | Empty output |
| M6 | Frame transaction with only a secp256k1 proof | Not approved |
| M7 | Rotation to a second delegate | Code is `0xef0101 || second delegate` |
| M7b | The stored key after rotation | Unchanged |

Not run: M2 (authorization in another account's transaction), M4 (a token's `permit`), M5 (`isValidSignature`; the test delegate has none).

## Cases that must fail

| Id | Check | Result |
|---|---|---|
| F1 | Setup reverts inside an atomic batch | Delegation undone; account still has no code |
| F2 | Setup reverts without the atomic batch | Account retired, no key stored |
| F2b | That account, sent a transaction with the old key's proof | Approved: the delegate's bootstrap still accepts the old key |
| F3 | Set-delegate to an address with no code | Accepted by the protocol |
| F3b | That account afterwards | Can no longer act |
| F6a | Setup called from another account | Reverts |
| F6b | Setup called a second time | Reverts; key unchanged |

Not run: F4, F5, F9, F10 (they test a wallet's interface, not the chain), F7 and F8 (a developer-mode node is not a public mempool).

## Gas measured

| Transaction | Gas used | Size |
|---|---:|---:|
| Legacy transfer of 1 wei | 21,000 | |
| Frame transaction, secp256k1 proof, default code, same transfer | 27,149 | |
| Frame transaction, leanSPHINCS proof, same transfer | 385,056 | 5,877 bytes |
| Variant B migration | 532,054 | 6,094 bytes |
| Variant A, the `SETSELFDELEGATE` transaction | 386,144 | |
| Deploying the 146-byte test delegate | 433,312 | |

- The leanSPHINCS figures are set by the data floor of 64 gas per byte, not by execution: the same transfer cost 385,056 whether its proof frame was given 30,000 or 21,300 gas.
- Set-delegate frame: 9,100 execution and 35,190 state gas, as the EIP states.
- Reference signer, pure Python on a laptop: 134 seconds to generate a key, 19 seconds per signature. This says nothing about an optimised or hardware signer.

## Creating a new post-quantum account, three ways

Same chain, same day. Each account ends up checking the same leanSPHINCS key. "First transaction" creates or migrates the account, stores the key, and transfers 1 wei.

| | Plain account, then migrate (variant B) | Contract account by CREATE2, 45-byte proxy | Contract account by CREATE2, own code (146 bytes) |
|---|---:|---:|---:|
| Funding the new address, paid by the funder | 204,600 | 204,600 | 204,600 |
| First transaction | 534,230 | 560,082 | 721,076 |
| of which state gas | 133,110 | 166,770 | 321,300 |
| Each later transfer | 385,056 | 384,864 | 384,864 |
| An ECDSA key ever existed for the address | Yes | No | No |

- The CREATE2 address is known before deployment and was funded before any code existed.
- The deploy frame is part of the validation prefix, so its limits count against the node's caps (100,000 execution gas, 500,000 state gas). A 400-byte account, needing 720,000 state gas, was rejected: "frame validation prefix exceeds gas limit". With one storage slot to write, about 260 bytes of code is the most a first transaction can deploy this way.
- Sending funds to an address that does not exist yet cost 204,600 gas, against 12,000 to one that does.

## What the run showed that the reading had not

1. **A proof frame is charged its full execution limit, and needs the verifier's cost plus 100.** 3,100 for secp256k1 and 21,300 for leanSPHINCS are accepted; 3,099 and 21,299 are rejected ("proof frame cannot cover its verifier"). Now requirement [T-6.5](../requirements/T-6.5.md).
2. **A frame can read status 1 and have had no effect.** In F1 the set-delegate frame's receipt says 1 although the batch was rolled back. The EIP says so: executed frames of a failed batch keep their status. Added to [T-6.4](../requirements/T-6.4.md).
3. **A retired account with no key stored is not dead if the delegate has a bootstrap path, and that is not good news.** It still obeys the old ECDSA key through a secp256k1 claim, while showing as migrated. See [O-7](../observations/O-7.md).
4. **A failed deployment still returns a contract address.** A deploy with too little gas had status 0 and an address with no code. Naming that address as delegate bricks the account. See [O-8](../observations/O-8.md).

## Limits

- One execution client. Others may behave differently, and this branch is still moving.
- Developer mode: no public mempool, no other validators, no consensus client.
- The delegate is test code written for this run, not a wallet.
- Checks that concern a wallet's interface were not, and cannot be, run here.
