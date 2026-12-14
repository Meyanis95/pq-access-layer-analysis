---
id: R-2
title: "The delegate cannot run"
path: eoa-to-8141-via-7851
steps: [5, 7, 8, 9]
who_prevents: [wallet-interface, smart-contract]
patterns: []
source: "EIP-7851, Security Considerations; EIP-8141, Accounts After Set-delegate"
---

## Scenario

The wallet names a delegate that is a precompile, is itself delegated, is the account itself, or holds no code. The protocol accepts any non-zero address. After the write no key can repair the delegation: the account can never act again, or cannot until code is deployed at that address.

The same happens on a second chain where the delegate address holds no code, and to a delegate that has no way to reach `SETSELFDELEGATE` when a bug needs fixing.

## Prevention

W-5.1 before naming a delegate, W-9.2 on each chain, C-5.7 for later repair, W-8.2 for rotation.
