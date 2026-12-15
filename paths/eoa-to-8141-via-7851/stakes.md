# What the user holds

The question a user asks is not "does this signature feature still work" but "do I keep what I have". This page lists the ways an account holds value in contracts, and what happens to each when the account migrates. The test is the same for all: hold a stake, migrate, try to exit.

Each run uses the real contract: its code and the storage the call reads are copied from mainnet to the test chain, with our own keys as holder, owner or signer. Scripts are in [`localnet/`](../../localnet/README.md). Run on a local chain on 2026-12-15.

| # | How the value is held | Run against | After migration | Checks |
|---|---|---|---|---|
| 1 | At the account's address: a token balance, shares, a deposit withdrawn by calling | USDC (Circle), 100 USDC held | **Kept.** Same address, moved with the new key. The old key can no longer move it | U1 to U7 |
| 2 | A signature feature, in a contract that asks accounts with code through ERC-1271 | USDC `permit`, Permit2 (Uniswap) | **Kept, with the new key**, if the wallet's code answers `isValidSignature`. About 400,000 to 490,000 gas | R2, R3 |
| 3 | A signature feature, `ecrecover` only | UNI token `permit` (Uniswap) | **The feature is lost.** The value is not: calling the contract directly still works | R1 |
| 4 | A signature given before migrating and not yet used: a permit, an order | UNI `permit` | **Void** from the moment the account migrates | P1, P2 |
| 5 | A smart wallet the account owns | Safe 1.4.1, one owner, 1 ETH | **Kept.** The owner's signature is refused; the owner calls the Safe itself with its new key | G1 to G3 |
| 6 | A wallet with fixed signers and no way to replace them | BitGo-style 2 of 3 (`0x097511b9…`), 1 ETH | **Kept while one signer has not migrated. Locked once all have.** A migrated signer can send, not co-sign | W1 to W6 |
| 7 | An exit that needs the holder's own signature: an escrow dispute, an airdrop claim, a payment channel | Not run | Expected: locked or lost, unless the contract has another exit | |
| 8 | A contract that gives `ecrecover` a fixed amount of gas | Our own verifier only (E2) | **Breaks for everyone on fork day**, migrated or not | E2 |
| 9 | A call sent with a gas limit that was just enough | Not run | Expected: fails until the sender raises the limit | |

## What this says to a wallet

- Rows 1, 2 and 5 are most of what a user holds, and they survive. A wallet can say so.
- Rows 3 and 4 cost a feature or a pending action, not funds. The wallet lists them before the confirmation ([INV-11](invariants.md)).
- Rows 6 and 7 are where funds lock. The wallet has to find them before the user confirms, and no tool lists them today ([G-1](../../gaps/G-1.md), [R-4](../../risks/R-4.md), [R-5](../../risks/R-5.md)).
- Row 5 depends on the version: Safe 1.4.1 asks an owner with code through the older `isValidSignature(bytes,bytes)`, which our test delegate does not answer. A wallet's code needs both forms to sign for a Safe without sending the transaction itself.

## Limits

- Only the storage a call reads is copied, at a new address. It is the real code, not a fork of mainnet.
- The account's code is our test delegate, not a wallet's.
- Rows 7 and 9 need state we could not build with our own keys (a listed claim, a counterparty, a real sender's limits). The largest fixed-gas contract known pays only on an oracle's proof, so row 8 has no real contract behind it yet.
- Categories and examples are taken from [ethereum/pq-chain-analysis](https://github.com/ethereum/pq-chain-analysis), study `eip-8151-impact`.

## Check ids

| Ids | Script |
|---|---|
| U1 to U7 | `localnet/user_assets_flow.py` |
| R1 to R3 | `localnet/mainnet_contracts_flow.py` |
| G, W, P | `localnet/stakes_flow.py` |
