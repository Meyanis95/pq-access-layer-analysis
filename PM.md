# Where we are

Project notes: current state, what is left, what we are waiting on. Updated 2026-12-16.

## State

- One path written: `eoa-to-8141-via-7851`, with 45 requirements, 12 risks, 9 gaps, 13 open questions, 11 observations.
- The path has been executed, on 2026-12-14:
  - on a local single-node chain (go-ethereum, `hegota-devnet-0` branch): 24 of 24 checks;
  - on hegota-devnet-0, the day it started: the same 24;
  - EIP-8151 through a signature-checking contract, on both: 8 of 8.
- Reviewed once by an independent reader playing a wallet engineer; the defects it found were fixed, and the corrected version has not been re-read end to end.
- No wallet, app or tooling team has used it yet.
- Published on 2026-12-14 at <https://github.com/Meyanis95/pq-access-layer-analysis>. Issues are the only contact for now.

## Findings so far

From running, not from reading. The scripts write their results to `runs/` and `localnet/.cache/`, both kept local.

1. A wallet that names a delegate without checking it holds code bricks the account ([O-8](observations/O-8.md)).
2. An account can read as migrated on chain and still obey the old key ([O-7](observations/O-7.md)).
3. A connected app can trigger the migration through an ordinary call unless the wallet filters it ([W-3.3](requirements/W-3.3.md)).
4. A proof frame is charged its full limit and needs exact values: 3,100 and 21,300 ([T-6.5](requirements/T-6.5.md)).
5. A frame can read status 1 and have had no effect ([T-6.4](requirements/T-6.4.md)).
6. Clients return frame receipts in different shapes ([O-9](observations/O-9.md)).
7. Clients disagree on which invalid transactions enter the pool ([O-10](observations/O-10.md)).
8. Cost: a post-quantum transfer is 385,056 gas against 21,000; the migration is 532,054; funding a new address is 204,600.
9. A contract that forwards a fixed 3,000 gas to `ecrecover` rejects every signer from fork day; a migrated signer is rejected unless it vouches in its own transaction ([O-11](observations/O-11.md)).
10. A migration needs no frame transaction: one EIP-7702 transaction retires the key for 67,665 gas. With a delegate that takes its key from a frame claim, the account ends retired with no key ([R-14](risks/R-14.md)).
11. `SETSELFDELEGATE` halts in an account that is not delegated; two changes of delegate in one transaction end on the second, and storage is kept.
12. A migration with no frame transaction and a proved key works: one EIP-7702 transaction, the leanSPHINCS signature verified in contract code, 377,952 gas against 532,054 for the frame variant ([C-9.1](requirements/C-9.1.md)). The Solidity verifier costs 17,966,699 gas to deploy, once.
13. `isValidSignature` with the new key works through the same verifier; a direct call is estimated at 390,174 gas ([C-5.6](requirements/C-5.6.md)).
14. Real mainnet code on the Hegotá chain ([stakes](paths/eoa-to-8141-via-7851/stakes.md)): a balance survives migration and moves with the new key (USDC); `permit` survives where the contract asks through ERC-1271 (USDC, Permit2) and is lost where it does not (UNI); a Safe owner must call the Safe itself; a wallet with fixed signers locks once all of them have migrated, or at the second migration of three when every approval is a signature (Ownbit). stETH `permit` is lost: it passes 65 bytes to ERC-1271. Unwrapping WETH pays with 2,300 gas, so it works only if the wallet's code does almost nothing when paid. A game that pays only callers without code (FoMo3D Long) locks a migrated player's winnings, with or without EIP-8151. All of it ran on hegota-devnet-0.

## To do

- [ ] Run the stakes not covered yet: an exit that needs the holder's signature (escrow, airdrop claim), a real fixed-gas contract, tight sender gas limits, a signed order, a contract that caps the gas of its call to `isValidSignature`.
- [ ] Get feedback from wallet teams. 
- [ ] Decide whether to cut the requirements that only restate an EIP and link to the EIP instead.
- [ ] Name a maintainer and a contact for results shared privately.
- [ ] Message signing after migration: what a wallet returns to an app, and how the signed hash is kept apart from a transaction's signature hash ([Q-5](open-questions/Q-5.md)).
- [ ] Run against a second client locally, to name which client does what on receipts and pool admission.
- [ ] Probe the public mempool rules one by one.
- [ ] Write the missing parts of the path: an old key on a hardware signer, replacing the post-quantum key, ERC-4337, what the wallet returns to apps.
- [ ] Other paths: moving to a new account, ERC-4337 first, doing nothing.
- [ ] Send the findings upstream where they belong: test cases, EIP security sections, the RPC definitions.

## Waiting on

| What | Who | Tracked |
|---|---|---|
| EIP-7851's place in the fork and its opcode number | Core developers, 2026-12-17 | [Q-1](open-questions/Q-1.md) |
| Final signature hash and transaction hash | EIP-8141 authors (devnet-1) | [Q-2](open-questions/Q-2.md) |
| Frame transactions in viem, ox, alloy | Their maintainers | [G-3](gaps/G-3.md) |
| RPC definitions for frame transactions | execution-apis | [G-8](gaps/G-8.md) |
| leanSPHINCS audit | lean-sphincs maintainers | [Q-8](open-questions/Q-8.md) |
| Positions reader, mempool checker, contract library, compiler support, sponsorship | No owner known | [G-1](gaps/G-1.md), [G-4](gaps/G-4.md), [G-5](gaps/G-5.md), [G-9](gaps/G-9.md), [G-6](gaps/G-6.md) |

## Sources this draft was written against

Read on 2026-12-13. The EIPs change weekly; a requirement is only as current as the commit it links.

| Text | Commit |
|---|---|
| EIP-8141 | `2a8d5a46` |
| EIP-7851 | `7620737a` (the devnet pins `3e077bf4`) |
| EIP-8151 | `78597b80` |
| [ethereum/lean-sphincs](https://github.com/ethereum/lean-sphincs) | scheme at `e03316df` |
| [pq-chain-analysis](https://github.com/ethereum/pq-chain-analysis) | for the `PQ-n` patterns named in risks |

Drafted with AI assistance from these sources.
