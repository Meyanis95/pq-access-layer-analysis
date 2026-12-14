---
id: W-1.1
title: "Classify the account from its raw code, per chain"
path: eoa-to-8141-via-7851
step: 1
domain: wallet-interface
kind: rule
status: draft
variant: both
source: "EIP-7851, Specification"
source_url: "https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#specification"
verify: "Unit test with one fixture per class; then against accounts on the devnet"
checkable: review
risks: []
gaps: [G-2]
questions: []
---

## Requirement

The wallet reads the account's raw code on each chain it supports and puts the account in exactly one of four classes.

## Detail

| Raw code | Class |
|---|---|
| empty | plain account |
| 23 bytes, starts with `0xef0100` | ECDSA-enabled delegation (EIP-7702) |
| 23 bytes, starts with `0xef0101` | ECDSA-disabled delegation (migrated) |
| anything else | contract |

- Read with `eth_getCode(address, "latest")`. Do not follow the delegation: the class is decided by the 23 bytes themselves.
- The last 20 bytes of an indicator are the delegate address.
- A wallet that only tests for the `0xef0100` prefix reads a migrated account as not delegated.

## How to check

Four fixtures, one per row, each classified correctly. On the devnet: an account before and after migration changes class from the first or second row to the third.
