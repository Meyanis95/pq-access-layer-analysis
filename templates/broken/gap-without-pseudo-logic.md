---
id: G-1
title: "Read the positions tied to an account's ECDSA key"
where: indexer
status: missing
blocks: [W-2.1, W-2.3]
exists_in: "partly: the pq-chain-analysis lookup answers per contract, not per account"
tracking: none
---

## What is missing

A wallet cannot ask: which contracts hold something for this account that only its ECDSA signature can release, and where is this address a signer? pq-chain-analysis classifies contracts; nothing joins that to one account's balances and roles.

## Proposed interface

```ts
type Position = {
  chainId: number
  contract: Address
  kind: 'exit-needs-signature' | 'signer-role' | 'signed-shortcut'
  pattern: string            // pq-chain-analysis pattern id, e.g. 'PQ-16'
  upgradeable: boolean | null
  heldUsd: number | null
  alternative: string | null // e.g. 'approve', 'approveHash', null when none
}
getKeyBoundPositions(account: Address, chainId: number): Promise<Position[]>
```

## Notes

1. Load the contracts the account has balances, allowances or roles in (indexer: token balances, vault shares, multisig owner sets).
2. For each, look up its pq-chain-analysis findings by address or by code family.
3. Keep the findings whose pattern is triggered by this account migrating (PQ-16, PQ-17, PQ-19, PQ-20, PQ-21).
4. For signer roles, read the contract's owner or signer set and test membership.
5. Return one `Position` per match, with the alternative path the finding names.

A contract missing from the dataset is unknown, not safe; the function has to say so.
