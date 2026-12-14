---
id: O-2
title: "Delegation detected by the 0xef0100 prefix only"
date: "December 2026"
domain: wallet-interface
kind: failed-scenario
leads_to: [W-1.1, G-2]
---

## Observed

Static read of a wallet's account-state code: it tests whether the account's code starts with `0xef0100`.

## Consequence

A migrated account (`0xef0101`) would be read as not delegated. Led to the four-class table of W-1.1.
