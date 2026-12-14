---
id: W-5.2
title: Variant A: a title with a colon and no quotes
path: eoa-to-8141-via-7851
step: 5
domain: wallet-interface
kind: rule
status: derived
variant: A
source: "EIP-7851, Abstract"
source_url: "https://github.com/ethereum/EIPs/blob/7620737a/EIPS/eip-7851.md#abstract"
verify: "Existing EIP-7702 tooling; then W-1.1"
checkable: devnet
risks: []
gaps: []
questions: []
---

## Requirement

In variant A the wallet first writes `0xef0100 || delegate` with an EIP-7702 authorization signed by the ECDSA key, pointing at the delegate that satisfies the requirements of this step.

## Detail

- At this point the ECDSA key still has full authority, including over the delegation. Nothing is retired yet.

## How to check

With existing EIP-7702 tooling, send the authorization. Expected: `eth_getCode(account)` is `0xef0100 || delegate`, and W-1.1 classifies it as ECDSA-enabled delegation.
