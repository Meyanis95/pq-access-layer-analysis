# Can this path be implemented today?

Read on 2026-12-13. "Today" means with released tools and a network a team can reach.

Short answer: the chain side of the path runs today on a local chain. We ran both variants end to end on 2026-12-14, on a local chain and on hegota-devnet-0, with a delegate in raw assembly and the reference signer ([run records](../../runs/)). What a team cannot do yet is build it with released tools: no compiler, no library release, no signer in a wallet's language. Step 2 has no data source, and steps 8 and 9 wait on open questions.

| Step | Can be built | Can be tested on | Blocked or slowed by |
|---|---|---|---|
| 1. Detect | Yes | Any network, with fixtures | [G-2](../../gaps/G-2.md): no library helper; a few lines to write by hand |
| 2. Check before proposing | No | Nowhere | [G-1](../../gaps/G-1.md): nothing returns the positions tied to an account's key |
| 3. Propose and explain | Yes | Interface review | Depends on step 2 for its content |
| 4. Create the key | Partly | Reference implementation | [G-7](../../gaps/G-7.md): reference signer is Python; scheme under audit ([Q-8](../../open-questions/Q-8.md)); no derivation standard ([Q-3](../../open-questions/Q-3.md)); hardware unknown ([Q-4](../../open-questions/Q-4.md)) |
| 5. Install the delegate | Partly | Local network | [G-9](../../gaps/G-9.md): no released compiler knows the instructions; [G-5](../../gaps/G-5.md): no shared library; [G-4](../../gaps/G-4.md): no mempool-rule checker |
| 6. Prove the new key | Partly | Vectors; local network | [G-3](../../gaps/G-3.md): library support is in open pull requests; [G-8](../../gaps/G-8.md): RPC definitions not merged |
| 7. Retire the old key | Partly | Local network | Opcode number provisional ([Q-1](../../open-questions/Q-1.md)); same library gaps as step 6 |
| 8. Live with it | Partly | Local network | How a migrated account signs messages is not settled ([Q-5](../../open-questions/Q-5.md), [Q-6](../../open-questions/Q-6.md)) |
| 9. Other chains | No | Nowhere | No other chain has announced support ([Q-10](../../open-questions/Q-10.md)) |

## What can be started now

None of this needs a network or an unreleased tool.

| Who | Do | Requirements |
|---|---|---|
| Wallet, interface | Classify accounts into the four classes, and stop offering ECDSA signing to a migrated one | [W-1.1](../../requirements/W-1.1.md), [W-1.2](../../requirements/W-1.2.md) |
| Wallet, contract | Read your current delegate: does it authorize with anything other than the account's own ECDSA key? | [C-5.3](../../requirements/C-5.3.md), [C-5.5](../../requirements/C-5.5.md), risk [R-1](../../risks/R-1.md) |
| Wallet, interface | Design the confirmation and decide how app requests that would trigger migration are refused | [W-3.1](../../requirements/W-3.1.md) to [W-3.6](../../requirements/W-3.6.md) |
| Library | Reproduce the official transaction vectors and the [flow fixtures](test-flow.md) | [T-6.1](../../requirements/T-6.1.md), [T-6.2](../../requirements/T-6.2.md), [T-6.3](../../requirements/T-6.3.md) |
| Signer | Reproduce the leanSPHINCS vectors with your implementation | [W-4.1](../../requirements/W-4.1.md) |
| App | Search for fixed gas on `ecrecover`, and for signature checks that try `ecrecover` before asking the account | [A-8.1](../../requirements/A-8.1.md), [A-8.2](../../requirements/A-8.2.md) |
| App | List the functions a migrated user could no longer call | [A-2.1](../../requirements/A-2.1.md) |
| Wallet, hardware | Ask your hardware vendors the questions of [Q-4](../../open-questions/Q-4.md) | [H-4.1](../../requirements/H-4.1.md) |

What we are waiting on, and from whom, is in [PM.md](../../PM.md).

## Not confirmed by us

- Which client did what on the devnet: its RPC is load-balanced and does not say. Clients already disagree on receipts and on pool admission ([devnet run](../../runs/2026-12-14-hegota-devnet-0.md)).
- The public mempool rules, one by one. The transactions of migrated accounts were relayed and included on the devnet, which answers [Q-7](../../open-questions/Q-7.md) for that network on that day; no transaction was built to probe each rule.
- Everything that concerns a wallet's interface.
