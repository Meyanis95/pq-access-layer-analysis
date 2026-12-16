# Invariants of the migration

What must hold in any wallet that migrates an account on this path, whatever its design. Recommendations to wallet teams: they are our reading of how the chain behaves, not protocol text. Each one names the run that shows what happens when it is broken, and the entries that detail it.

MUST and SHOULD are used as in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119). Ids are stable. Check ids (B, A, M, E, X, F) are those of the [test flow](test-flow.md).

## What the wallet does

| Id | Invariant | Broken, this happens | Shown by | Entries |
|---|---|---|---|---|
| INV-1 | The old key MUST NOT be retired unless the new key has been proved on chain for this account. | The account is retired with no key that controls it. | F2, X3 | [W-6.1](../../requirements/W-6.1.md), [W-6.2](../../requirements/W-6.2.md), [C-9.1](../../requirements/C-9.1.md), [R-3](../../risks/R-3.md), [R-14](../../risks/R-14.md) |
| INV-2 | Installing the delegate, storing the key and retiring the old key MUST all take effect or none: the atomic batch flag with frames, one call that reverts as a whole without them. | A half-done migration: code installed, no key stored. | F1, F2, X6c | [W-6.2](../../requirements/W-6.2.md), [W-7.2](../../requirements/W-7.2.md), [R-3](../../risks/R-3.md) |
| INV-3 | The wallet MUST check the delegate before naming it: it holds code, is not itself delegated, is not the account or a precompile, and is the code the wallet expects on this chain. | The account points at code that cannot run and can no longer act. | F3 | [W-5.1](../../requirements/W-5.1.md), [W-9.2](../../requirements/W-9.2.md), [R-2](../../risks/R-2.md), [O-8](../../observations/O-8.md) |
| INV-4 | The delegate MUST NOT accept the account's old key once a key is stored. | The account reads as migrated and still obeys the old key. | M6, F2 | [C-5.3](../../requirements/C-5.3.md), [C-5.5](../../requirements/C-5.5.md), [R-1](../../risks/R-1.md), [O-7](../../observations/O-7.md) |
| INV-5 | The wallet MUST read the account's code and stored key on chain before reporting the migration as done. A receipt status is not enough. | A frame reports success and changed nothing; the user is told they are migrated. | B2, B3, X3 | [W-7.3](../../requirements/W-7.3.md), [T-6.4](../../requirements/T-6.4.md) |
| INV-6 | An account whose code is `0xef0100 \|\| delegate` MUST be treated as controlled by the old key. Only `0xef0101 \|\| delegate` with a stored key is migrated. | A failed migration leaves the account delegated; the wallet shows it as safe. | X6c, A1 | [W-1.1](../../requirements/W-1.1.md) |
| INV-7 | A connected app MUST NOT be able to start or pre-fill the migration. A call to the account's own address with data `0xca5eb5e1 \|\| address`, or to a function that executes `SETSELFDELEGATE`, never goes through an ordinary approval. | An app migrates the user onto a delegate the app chose. | F5 (not run: needs a wallet) | [W-3.3](../../requirements/W-3.3.md), [R-10](../../risks/R-10.md) |
| INV-8 | After migration the wallet MUST NOT sign anything with the old key for this account on this chain: transactions, authorizations, messages. | Signatures that nodes and contracts reject; an app left waiting. | M1, E4 | [W-1.2](../../requirements/W-1.2.md), [W-8.1](../../requirements/W-8.1.md) |

## What the wallet shows

| Id | Invariant | Broken, this happens | Shown by | Entries |
|---|---|---|---|---|
| INV-9 | The migration MUST be presented as irreversible, in a confirmation of its own, separate from a transaction approval. | The user retires a key believing they can go back. | No instruction restores `0xef0100` or an empty code | [W-3.1](../../requirements/W-3.1.md), [W-3.2](../../requirements/W-3.2.md) |
| INV-10 | Status MUST be shown per chain, and state only what that chain retires. The account is never "migrated" as a whole. | The user believes the old key is dead everywhere; it still moves funds on another chain. | X2, X7 and X8 (not run: no such chain) | [W-3.4](../../requirements/W-3.4.md), [W-9.1](../../requirements/W-9.1.md), [W-9.3](../../requirements/W-9.3.md), [R-7](../../risks/R-7.md), [R-13](../../risks/R-13.md) |
| INV-11 | Before the confirmation the wallet MUST show what stops working for this account: signatures already given to contracts, and positions whose only exit is a signature of the old key. | A permit, an order or a withdrawal is rejected after migration; in an immutable contract the funds lock. | E4, E6, P2, W6, O4, F1 ([stakes](stakes.md)) | [W-2.1](../../requirements/W-2.1.md), [W-2.4](../../requirements/W-2.4.md), [W-3.5](../../requirements/W-3.5.md), [R-4](../../risks/R-4.md), [R-6](../../risks/R-6.md) |
| INV-12 | The wallet MUST show which delegate the account moves to and where that code comes from. | The user cannot tell the wallet's code from someone else's. | F3 | [W-3.6](../../requirements/W-3.6.md), [R-10](../../risks/R-10.md) |
| INV-13 | The wallet SHOULD show the cost before the confirmation: of the migration, and of each transaction after it. | The user learns afterwards that a transfer costs eighteen times more gas. | Measured: migration 532,054 gas; transfer 385,056 against 21,000 | [PM.md](../../PM.md) |

## Not invariants yet

- **INV-7 has not been tested on a wallet.** It follows from the format of the call, not from a run.
- **INV-11 cannot be met today.** No tool lists the positions tied to a key ([G-1](../../gaps/G-1.md)).
- **Open:** how to present the new key's backup and its signature limit ([W-4.2](../../requirements/W-4.2.md), [W-4.3](../../requirements/W-4.3.md)), and when to offer a new account instead of keeping the address. Too little is known to state either as a rule.
