---
id: R-8
title: "The key signs more than its limit"
path: eoa-to-8141-via-7851
loss: funds-lost
steps: [4, 8]
who_prevents: [wallet, hardware]
patterns: []
source: "EIP-8141, leanSPHINCS Signature Limit"
---

## Scenario

A leanSPHINCS key is specified for a limited number of signatures. Each further signature beyond it weakens the key. The protocol does not count. A key restored on several devices, each with its own counter, passes the limit without any device noticing.

## Prevention

W-4.2: one count per key across devices, and rotation before the limit.
