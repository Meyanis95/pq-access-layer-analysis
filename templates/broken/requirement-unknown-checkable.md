---
id: W-6.3
title: "One pending frame transaction per account"
path: eoa-to-8141-via-7851
step: 6
domain: wallet-interface
kind: rule
status: derived
variant: both
source: "EIP-8141, Acceptance Algorithm"
source_url: "https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#acceptance-algorithm"
verify: "Devnet: submit two frame transactions with consecutive nonces"
checkable: hegota-devnet-0
risks: [R-11]
gaps: [G-4]
questions: []
---

## Requirement

The wallet keeps at most one frame transaction pending per account in the public mempool and replaces it only with the same nonce and higher fees.

## Detail

- A replacement raises both `max_fee` and `max_priority_fee_per_gas` by the node's minimum increment; 10% is the conventional default.
- Several actions go into one transaction as separate frames (64 frames at most).
- This is relay policy, not consensus.

## How to check

On the devnet, submit two frame transactions from one account with consecutive nonces. Expected: the node keeps the first and rejects the second. Resubmit the first with the same nonce and both fee fields raised by 10%. Expected: it replaces the pending one. The wallet's interface never offers a second send while one is pending.
