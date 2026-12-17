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

1. A wallet that names a delegate without checking it holds code bricks the account ([O-8](observations.md#O-8)).
2. An account can read as migrated on chain and still obey the old key ([O-7](observations.md#O-7)).
3. A connected app can trigger the migration through an ordinary call unless the wallet filters it ([W-3.3](requirements.md#W-3.3)).
4. A proof frame is charged its full limit and needs exact values: 3,100 and 21,300 ([T-6.5](requirements.md#T-6.5)).
5. A frame can read status 1 and have had no effect ([T-6.4](requirements.md#T-6.4)).
6. Clients return frame receipts in different shapes ([O-9](observations.md#O-9)).
7. Clients disagree on which invalid transactions enter the pool ([O-10](observations.md#O-10)).
8. Cost: a post-quantum transfer is 385,056 gas against 21,000; the migration is 532,054; funding a new address is 204,600.
9. A contract that forwards a fixed 3,000 gas to `ecrecover` rejects every signer from fork day; a migrated signer is rejected unless it vouches in its own transaction ([O-11](observations.md#O-11)).
10. A migration needs no frame transaction: one EIP-7702 transaction retires the key for 67,665 gas. With a delegate that takes its key from a frame claim, the account ends retired with no key ([R-14](risks.md#R-14)).
11. `SETSELFDELEGATE` halts in an account that is not delegated; two changes of delegate in one transaction end on the second, and storage is kept.
12. A migration with no frame transaction and a proved key works: one EIP-7702 transaction, the leanSPHINCS signature verified in contract code, 377,952 gas against 532,054 for the frame variant ([C-9.1](requirements.md#C-9.1)). The Solidity verifier costs 17,966,699 gas to deploy, once.
13. `isValidSignature` with the new key works through the same verifier; a direct call is estimated at 390,174 gas ([C-5.6](requirements.md#C-5.6)).
14. Real mainnet code on the Hegotá chain ([stakes](paths/eoa-to-8141-via-7851/results.md#stakes)): a balance survives migration and moves with the new key (USDC); `permit` survives where the contract asks through ERC-1271 (USDC, Permit2) and is lost where it does not (UNI); a Safe owner must call the Safe itself; a wallet with fixed signers locks once all of them have migrated, or at the second migration of three when every approval is a signature (Ownbit). stETH `permit` is lost: it passes 65 bytes to ERC-1271. Unwrapping WETH pays with 2,300 gas, so it works only if the wallet's code does almost nothing when paid. A game that pays only callers without code (FoMo3D Long) locks a migrated player's winnings, with or without EIP-8151. All of it ran on hegota-devnet-0.
15. An exit that needs the holder's own signature locks a migrated account: run on a real payment-channel contract, both exits refused ([stakes](paths/eoa-to-8141-via-7851/results.md#stakes), row 7).
16. Contracts that recognise a delegated account by the prefix `0xef0100` take a migrated one (`0xef0101`) for a contract when someone else submits the call: Optimism's bridge refuses the deposit, its portal credits an aliased address ([R-15](risks.md#R-15)). A frame transaction sent by the account itself is not affected.
17. One leanSPHINCS signature is both a message signature and a transaction proof when the signed value is a signature hash; a wallet must wrap every message ([INV-14](paths/eoa-to-8141-via-7851/wallet-guide.md#invariants)).
18. The account and migrator published by argotorg/pq-contracts migrate an account and move its USDC in all three builds. The account has no `isValidSignature`, and the migrator stores the key without proving it.
19. The public mempool rules are enforced by our local go-ethereum node, rule by rule, and not by hegota-devnet-0, which included six of seven rule-breaking transactions ([O-12](observations.md#O-12)).
20. Receiving an ERC-721 or ERC-1155 token calls the account's code: without the receiver functions a migrated account is refused `safeTransferFrom` and every ERC-1155 transfer ([stakes](paths/eoa-to-8141-via-7851/results.md#stakes), row 13).

## To do

- [ ] Run the stakes not covered yet: a real fixed-gas contract, tight sender gas limits, a signed order, a contract that caps the gas of its call to `isValidSignature`.
- [ ] Take the five lookup gaps ([G-10](gaps.md#G-10) to [G-14](gaps.md#G-14), listed in [exposure](paths/eoa-to-8141-via-7851/wallet-guide.md#lookups)) to the people who could build them: pq-chain-analysis, indexers, wallet back ends.
- [ ] Map the other contracts that recognise a delegated account by the prefix `0xef0100` (EntryPoint v0.8, Across): two are run, 1,847 codes hold the prefix.
- [ ] Get feedback from wallet teams. 
- [ ] Message signing after migration: what a wallet returns to an app for `personal_sign` and typed data ([Q-5](open-questions.md#Q-5)). The on-chain side is run.
- [ ] Run against a second client locally, to name which client does what on receipts and pool admission.
- [ ] Probe the remaining public mempool rules: calls into a delegated account, the frame shapes, the paymaster rules.
- [ ] Write the missing parts of the path: an old key on a hardware signer, replacing the post-quantum key, ERC-4337, what the wallet returns to apps.
- [ ] Other paths: moving to a new account, ERC-4337 first, doing nothing.
- [ ] Send the findings upstream where they belong: test cases, the RPC definitions.

## Waiting on

| What | Who | Tracked |
|---|---|---|
| EIP-7851's place in the fork and its opcode number | Core developers, 2026-12-17 | [Q-1](open-questions.md#Q-1) |
| Final signature hash and transaction hash | EIP-8141 authors (devnet-1) | [Q-2](open-questions.md#Q-2) |
| Frame transactions in viem, ox, alloy | Their maintainers | [G-3](gaps.md#G-3) |
| RPC definitions for frame transactions | execution-apis | [G-8](gaps.md#G-8) |
| leanSPHINCS audit | lean-sphincs maintainers | [Q-8](open-questions.md#Q-8) |
| Positions reader, mempool checker, contract library, compiler support, sponsorship | No owner known | [G-1](gaps.md#G-1), [G-4](gaps.md#G-4), [G-5](gaps.md#G-5), [G-9](gaps.md#G-9), [G-6](gaps.md#G-6) |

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
