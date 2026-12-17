# What a wallet has to do

Three things, from our runs and from the cases of pq-chain-analysis: what must hold during a migration, what to look up for the account before proposing one, and what to tell the user they keep. The runs behind each line are in [results.md](results.md).

## <a id="invariants"></a>Invariants of the migration

What must hold in any wallet that migrates an account on this path, whatever its design. Recommendations to wallet teams: they are our reading of how the chain behaves, not protocol text. Each one names the run that shows what happens when it is broken, and the entries that detail it.

MUST and SHOULD are used as in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119). Ids are stable. Check ids (B, A, M, E, X, F) are those of the [test flow](results.md#flow).

### What the wallet does

| Id | Invariant | Broken, this happens | Shown by | Entries |
|---|---|---|---|---|
| INV-1 | The old key MUST NOT be retired unless the new key has been proved on chain for this account. | The account is retired with no key that controls it. | F2, X3 | [W-6.1](../../requirements.md#W-6.1), [W-6.2](../../requirements.md#W-6.2), [C-9.1](../../requirements.md#C-9.1), [R-3](../../risks.md#R-3), [R-14](../../risks.md#R-14) |
| INV-2 | Installing the delegate, storing the key and retiring the old key MUST all take effect or none: the atomic batch flag with frames, one call that reverts as a whole without them. | A half-done migration: code installed, no key stored. | F1, F2, X6c | [W-6.2](../../requirements.md#W-6.2), [W-7.2](../../requirements.md#W-7.2), [R-3](../../risks.md#R-3) |
| INV-3 | The wallet MUST check the delegate before naming it: it holds code, is not itself delegated, is not the account or a precompile, and is the code the wallet expects on this chain. | The account points at code that cannot run and can no longer act. | F3 | [W-5.1](../../requirements.md#W-5.1), [W-9.2](../../requirements.md#W-9.2), [R-2](../../risks.md#R-2), [O-8](../../observations.md#O-8) |
| INV-4 | The delegate MUST NOT accept the account's old key once a key is stored. | The account reads as migrated and still obeys the old key. | M6, F2 | [C-5.3](../../requirements.md#C-5.3), [C-5.5](../../requirements.md#C-5.5), [R-1](../../risks.md#R-1), [O-7](../../observations.md#O-7) |
| INV-5 | The wallet MUST read the account's code and stored key on chain before reporting the migration as done. A receipt status is not enough. | A frame reports success and changed nothing; the user is told they are migrated. | B2, B3, X3 | [W-7.3](../../requirements.md#W-7.3), [T-6.4](../../requirements.md#T-6.4) |
| INV-6 | An account whose code is `0xef0100 \|\| delegate` MUST be treated as controlled by the old key. Only `0xef0101 \|\| delegate` with a stored key is migrated. | A failed migration leaves the account delegated; the wallet shows it as safe. | X6c, A1 | [W-1.1](../../requirements.md#W-1.1) |
| INV-7 | A connected app MUST NOT be able to start or pre-fill the migration. A call to the account's own address with data `0xca5eb5e1 \|\| address`, or to a function that executes `SETSELFDELEGATE`, never goes through an ordinary approval. | An app migrates the user onto a delegate the app chose. | F5 (not run: needs a wallet) | [W-3.3](../../requirements.md#W-3.3), [R-10](../../risks.md#R-10) |
| INV-8 | After migration the wallet MUST NOT sign anything with the old key for this account on this chain: transactions, authorizations, messages. | Signatures that nodes and contracts reject; an app left waiting. | M1, E4 | [W-1.2](../../requirements.md#W-1.2), [W-8.1](../../requirements.md#W-8.1) |
| INV-14 | The wallet MUST NOT sign a bare 32-byte value with the post-quantum key. Every message is wrapped (EIP-191 or EIP-712) before it is signed. | An app asks for a "message" signature that is a valid proof for a transaction of the account. | S1 | [W-8.1](../../requirements.md#W-8.1), [Q-5](../../open-questions.md#Q-5) |

### What the wallet shows

| Id | Invariant | Broken, this happens | Shown by | Entries |
|---|---|---|---|---|
| INV-9 | The migration MUST be presented as irreversible, in a confirmation of its own, separate from a transaction approval. | The user retires a key believing they can go back. | No instruction restores `0xef0100` or an empty code | [W-3.1](../../requirements.md#W-3.1), [W-3.2](../../requirements.md#W-3.2) |
| INV-10 | Status MUST be shown per chain, and state only what that chain retires. The account is never "migrated" as a whole. | The user believes the old key is dead everywhere; it still moves funds on another chain. | X2, X7 and X8 (not run: no such chain) | [W-3.4](../../requirements.md#W-3.4), [W-9.1](../../requirements.md#W-9.1), [W-9.3](../../requirements.md#W-9.3), [R-7](../../risks.md#R-7), [R-13](../../risks.md#R-13) |
| INV-11 | Before the confirmation the wallet MUST show what stops working for this account: signatures already given to contracts, and positions whose only exit is a signature of the old key. | A permit, an order or a withdrawal is rejected after migration; in an immutable contract the funds lock. | E4, E6, P2, W6, O4, N1 ([stakes](results.md#stakes)) | [W-2.1](../../requirements.md#W-2.1), [W-2.4](../../requirements.md#W-2.4), [W-3.5](../../requirements.md#W-3.5), [R-4](../../risks.md#R-4), [R-6](../../risks.md#R-6) |
| INV-12 | The wallet MUST show which delegate the account moves to and where that code comes from. | The user cannot tell the wallet's code from someone else's. | F3 | [W-3.6](../../requirements.md#W-3.6), [R-10](../../risks.md#R-10) |
| INV-13 | The wallet SHOULD show the cost before the confirmation: of the migration, and of each transaction after it. | The user learns afterwards that a transfer costs eighteen times more gas. | Measured: migration 532,054 gas; transfer 385,056 against 21,000 | [PM.md](../../PM.md) |

### Not invariants yet

- **INV-7 has not been tested on a wallet.** It follows from the format of the call, not from a run.
- **INV-11 cannot be met today.** No tool lists the positions tied to a key ([G-1](../../gaps.md#G-1)).
- **Open:** how to present the new key's backup and its signature limit ([W-4.2](../../requirements.md#W-4.2), [W-4.3](../../requirements.md#W-4.3)), and when to offer a new account instead of keeping the address. Too little is known to state either as a rule.

## <a id="lookups"></a>Finding what the account's ECDSA key is tied to

With EIP-8151, a migrated account's old signatures stop counting in contracts. Before it proposes a migration, a wallet has to answer three questions for the account in front of it:

1. Where is this key relied on?
2. What has to happen before the key is retired, and who has to do it?
3. What goes into the migration transaction?

This section takes every case of [ethereum/pq-chain-analysis](https://github.com/ethereum/pq-chain-analysis) that a migrating account can trigger, and says what the wallet must learn, how it could find it, and what is missing. Counts are the registry's cards for mainnet on 2026-12-16; they grow daily, and a contract that is not in the registry is not cleared.

### The cases

| Case (registry pattern) | Cards | What the wallet must learn about this account | How it can be found | Before the key is retired |
|---|---|---|---|---|
| A signed shortcut beside a direct call: permit, signed order, relayed call (PQ-19) | 11,406 | Which signatures it has given that are not used yet | The wallet's own record ([G-14](../../gaps.md#G-14)) | Use or cancel them. Nothing locks |
| Its own signature is the only way out: escrow, claim, channel (PQ-16) | 64 | Whether it holds anything in such a contract | Contracts that recovered it ([G-10](../../gaps.md#G-10)), each with its class ([G-12](../../gaps.md#G-12)) | Exit first. The account alone can do it |
| Entry only by its own signature (PQ-21) | 152 | Nothing held; services it can no longer join | Class of the contract ([G-12](../../gaps.md#G-12)) | Show it |
| It is a trusted signer: a multisig signer, an operator key (PQ-17) | 8,558 | Every contract that names it, used or not | Contracts that store it ([G-11](../../gaps.md#G-11)); for a Safe, the Safe service | Rotate the key, or move the funds. Needs co-signers or an admin |
| It owns a wallet with replaceable owners, a Safe (PQ-12) | 66 | Which ones, and which signature form each asks | Same as above | Nothing: the owner calls the wallet itself ([stakes](results.md#stakes), row 5) |
| Its own EIP-7702 logic accepts only its own key (PQ-20) | 342 | The delegate it runs now, and the one it will run | `eth_getCode`, then the class of the delegate ([G-12](../../gaps.md#G-12), [G-2](../../gaps.md#G-2)) | Choose a delegate that checks the new key |
| A contract pays out only to a caller without code (PQ-26) | 15 | Whether it holds anything there | Contracts it has used, each with its class ([G-12](../../gaps.md#G-12)) | Withdraw first. Holds without EIP-8151 too |
| Someone else relies on a signature it gave, checked again later (PQ-15) | 65 | Open channels, vouchers, submitted results | The wallet's record ([G-14](../../gaps.md#G-14)) and the class | Settle first: the loss falls on the other party |
| Pending ERC-4337 operations that recover it (PQ-23) | 4 | Its own pending operations | The bundler it used | Wait for them or drop them |
| After migration: which contracts accept the new key (PQ-13 accepted; PQ-3, 65 bytes only; PQ-2, ECDSA first; PQ-1, ECDSA only) | census | For each contract it uses: asked through ERC-1271, in which form, with how many bytes | Class ([G-12](../../gaps.md#G-12)); a simulated call as the migrated account ([G-13](../../gaps.md#G-13)) | Show what is lost ([stakes](results.md#stakes), rows 2, 3, 3b) |

Not tied to one account, so not a lookup: fixed gas given to `ecrecover` (PQ-14, 240 cards) and gas limits that were just enough (PQ-18, 279) fail for everyone on the day of the fork. A wallet only has to estimate gas under the new price.

Not in the registry, because they come from EIP-7851 and not from EIP-8151:

- Contracts that recognise a delegated account by the exact prefix `0xef0100` (the registry counted 1,847 such codes and left them out of scope). A migrated account carries `0xef0101`. Run on two of them ([stakes](results.md#stakes), row 12); the others are not mapped.
- Contracts that pay with 2,300 gas: the account's code now runs on every payment ([stakes](results.md#stakes), row 10).

### What is missing

| Piece | Answers | Today | Gap |
|---|---|---|---|
| Which contracts have recovered this address | Every place the key was actually used | Traced by the registry's study for 100,000 blocks; not published per address | [G-10](../../gaps.md#G-10) |
| Which contracts store this address | Roles never used: a dormant signer of a wallet | The Safe service, for Safes only | [G-11](../../gaps.md#G-11) |
| The class of a contract and its way out, as data | What migrating does there and the call that avoids it | Cards for a reader, mainnet only | [G-12](../../gaps.md#G-12) |
| A simulated call as the migrated account | Whether one exit really fails | The registry's own engine; no public endpoint | [G-13](../../gaps.md#G-13) |
| A record of signatures given | Permits, orders and vouchers not used yet | Nothing | [G-14](../../gaps.md#G-14) |
| The join of all of these for one account | The list the wallet shows | Nothing | [G-1](../../gaps.md#G-1) |
| The same on other chains | Everything above, per chain | Nothing: the registry is mainnet | [Q-10](../../open-questions.md#Q-10) |

Three limits no tool removes:

- **Unknown is not safe.** A contract nobody classified has to be shown as not checked.
- **Unverified code.** The registry reads it from bytecode and marks those cards as candidates.
- **Signatures made elsewhere.** A wallet cannot list what the same key signed in another wallet.

### What the findings change in the migration

| Finding | Who can act | Where it goes |
|---|---|---|
| An exit only the account can make (PQ-16, PQ-26), a signature to use or cancel (PQ-19) | The account | Transactions before the migration. Whether they can be earlier frames of the migration transaction itself is not run |
| A signer role (PQ-17), a fixed-signer wallet | Co-signers or an admin | Outside the wallet. The migration is blocked until it is done, or the user is told what locks ([INV-11](#invariants)) |
| The delegate (PQ-20), ERC-1271 in both forms, the payment path within 2,300 gas | The wallet's own code | The delegate the migration installs |
| A lost shortcut with a direct call left (PQ-19, PQ-21, PQ-3) | Nobody | Shown before the confirmation |

## <a id="keeps"></a>What the user keeps

Row numbers are those of [what the user holds](results.md#stakes).

- Rows 1, 2 and 5 are most of what a user holds, and they survive. A wallet can say so.
- Rows 3 and 4 cost a feature or a pending action, not funds. The wallet lists them before the confirmation ([INV-11](#invariants)).
- Rows 6, 6b, 7 and 11 are where funds lock. Row 6b locks earliest: one signer who migrates a personal account can be the one that does it. The wallet has to find them before the user confirms, and no tool lists them today ([G-1](../../gaps.md#G-1), [R-4](../../risks.md#R-4), [R-5](../../risks.md#R-5)).
- Row 12 matters when someone else submits for the account (a relayer, an ERC-4337 bundler): the call is then treated as a contract's. A frame transaction sent by the account itself is not affected ([R-15](../../risks.md#R-15)).
- Row 10 is a rule for the wallet's code: what runs on a plain payment must fit in 2,300 gas.
- Row 13 is another: the code must answer `onERC721Received`, `onERC1155Received` and `onERC1155BatchReceived`, or the user cannot be sent most tokens of these kinds.
- Row 5 depends on the version: Safe 1.4.1 asks an owner with code through the older `isValidSignature(bytes,bytes)`, which our test delegate does not answer. A wallet's code needs both forms to sign for a Safe without sending the transaction itself.
