---
id: W-5.1
title: "Check the delegate before naming it"
path: eoa-to-8141-via-7851
step: 5
domain: wallet-interface
kind: rule
status: eip
variant: both
source: "EIP-7851, Security Considerations"
source_url: "https://github.com/ethereum/EIPs/blob/master/EIPS/eip-7851.md#security-considerations"
verify: "Unit test with a delegate of each bad kind; local network"
checkable: review
risks: [R-2, R-10]
gaps: [G-2]
questions: []
---

## Requirement

Before naming a delegate, the wallet checks that the address holds code, that this code is not a delegation indicator, that the address is not a precompile, and that the code was not deployed by the transaction that names it.

## Source text

> "Wallet code must verify the new delegate before naming it."

> "The wallet must also check that the new delegate holds code that is not a delegation indicator."

EIP-8141, on the set-delegate operation, adds: "The software that builds the transaction has to check it."

## Detail

- The protocol does not check. A delegate that is a precompile or is itself delegated resolves to code that cannot execute: the account can never act again.
- A delegate that holds no code yet leaves the account unusable until code is deployed there, and whoever can deploy at that address then controls the account.
- A delegate created in the same transaction can still be removed by `SELFDESTRUCT` (EIP-8141, Accounts After Set-delegate).
- Precompile here means every address in the range EIP-1352 reserves for precompiles, which also holds the protocol verifiers `0x81a1` and `0x81a3`.
- A call that follows in the same transaction does not prove the delegate holds code: a call to an account without code succeeds.

## How to check

The wallet refuses each of: an address without code, a precompile, an address holding `0xef0100...`, an address holding `0xef0101...`, the account itself, a contract deployed earlier in the same transaction.
