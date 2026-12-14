---
id: W-2.1
title: "List assets reachable only through the account's ECDSA signature"
path: eoa-to-8141-via-7851
step: 2
domain: apps
kind: rule
status: derived
variant: both
source: "EIP-8141, Accounts After Set-delegate"
source_url: "https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#accounts-after-set-delegate"
verify: "Manual, against a test account with a permit-only position; no tool exists yet"
checkable: no
risks: [R-4]
gaps: [G-1]
questions: []
---

## Requirement

Before proposing migration, the wallet lists the assets and positions that only the account's own ECDSA signature can move and, unless its delegate vouches for such signatures (C-5.8), has the user move them or arrange another authorization path first.

## Detail

- With EIP-8151 active, `ecRecover` returns nothing for the account once the delegation is written, unless the account vouches for that exact input.
- The EIP addresses the owner: "If the wallet cannot vouch, the owner should move assets accessible only through such signatures or arrange another authorization path before migration." That the wallet finds these assets for the owner is our reading.
- What "reachable only through a signature" means in practice: an exit, claim or withdrawal function that checks `ecrecover(...) == user` and has no direct-call equivalent.

## How to check

A test account holding a position in a contract whose only exit checks the user's signature is flagged before the confirmation screen.
