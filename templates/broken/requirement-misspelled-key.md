---
id: W-3.6
title: "Show the delegate and where it comes from"
path: eoa-to-8141-via-7851
step: 3
domain: wallet-interface
kind: ui-invariant
status: proposed
variant: both
source: none
verify: "Interface review"
checkable: review
risk: [R-10]
gaps: []
questions: []
---

## Requirement

The confirmation shows the delegate address and identifies it as code the wallet ships, by checking the address and its code hash against a list built into the wallet. A delegate the wallet does not recognise is refused, or shown with a warning that this code will fully control the account.

## How to check

Start a migration naming a delegate that is not on the wallet's list. Expected: refusal, or a warning that this code will fully control the account.
