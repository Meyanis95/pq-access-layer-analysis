---
id: W-1.2
title: "Never sign with the ECDSA key for a migrated account"
path: eoa-to-8141-via-7851
step: 1
domain: wallet-interface
kind: rule
status: derived
variant: both
source: "EIP-7851, Validation"
verify: "Official tests `test_locked_accounts.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip7851_code_controlled_delegation"
checkable: devnet
risks: []
gaps: []
questions: []
---

## Requirement

For an account whose code is 23 bytes starting with `0xef0101`, the wallet builds no ECDSA-authenticated transaction (types 0 to 4) and no EIP-7702 authorization signed by that account.

## Detail

- An ECDSA-authenticated transaction from such a sender is invalid and must not be included; pools reject it.
- An EIP-7702 authorization signed by such an account is skipped.
- Pools also evict pending ECDSA transactions once the sender becomes ECDSA-disabled.

## How to check

Submit a type 2 transaction from a migrated account to a devnet node: it is rejected. Include an authorization signed by the account in someone else's type 4 transaction: it is skipped and the account's code does not change. The wallet's send flow for that account offers neither.
