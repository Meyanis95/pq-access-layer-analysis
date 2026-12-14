---
id: C-5.3
title: "Authorize without the account's own ECDSA key"
path: eoa-to-8141-via-7851
step: 5
domain: smart-contract
kind: rule
status: eip
variant: both
source: "EIP-7851, Security Considerations"
source_url: "https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#security-considerations"
verify: "Code review, then replay on a local network with the account migrated"
checkable: review
risks: [R-1]
gaps: []
questions: []
---

## Requirement

The delegate can authorize spending without relying on the delegating account's protocol-level ECDSA authority.

## Detail

- A delegate that authorizes only when `ecrecover(...) == address(this)` stops authorizing anything once the account is migrated and EIP-8151 is active.
- The EIP's wording: wallets should refuse to execute `SETSELFDELEGATE` unless the proposed delegate can authorize spending this way.

## How to check

With the account migrated on a local network, a transaction authorized by the new key executes, and every entry point of the delegate has been tried.
