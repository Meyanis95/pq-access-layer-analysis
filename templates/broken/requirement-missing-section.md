---
id: C-5.1
title: "Approve only on a check that binds every sender frame"
path: eoa-to-8141-via-7851
step: 5
domain: smart-contract
kind: rule
status: eip
variant: both
source: "EIP-8141, Execution Approval Authorizes All Subsequent Sender Frames"
source_url: "https://github.com/ethereum/EIPs/blob/2a8d5a46/EIPS/eip-8141.md#execution-approval-authorizes-all-subsequent-sender-frames"
verify: "Official tests `test_hasclaim.py` and `test_approval_edges.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions"
checkable: local
risks: []
gaps: [G-5, G-9]
questions: []
---

## Requirement

The delegate's validation code grants `APPROVE_EXECUTION` only after a check that binds the approval to every `SENDER` frame of the transaction. For the account's main key that check is `HASCLAIM(LEANSPHINCS_VERIFIER, stored_key, TXPARAM(0x08)) == 1`.

## Source text

> "Custom validation contracts that grant `APPROVE_EXECUTION` should verify against the canonical signature hash, or otherwise constrain every subsequent `SENDER` frame, before approving."

## Detail

```text
require(HASCLAIM(LEANSPHINCS_VERIFIER, stored_key, TXPARAM(0x08)))   // canonical signature hash
APPROVE(0, 0, scope)                                                  // offset, length, scope; scope allowed by frame.flags
```

- `stored_key` is `keccak256(pk)`, kept in the account's storage.
- `TXPARAM(0x08)` is the canonical signature hash. It covers the full frame list.
- An approval based on a proof over an explicit `msg` authorizes an open-ended list of `SENDER` frames: anyone can reuse it with other frames.
- The `verifier` operand is the constant address, never a value taken from calldata.
- Another authorization (a session key, a second factor) is allowed if it constrains every subsequent `SENDER` frame itself.

## Checking

A transaction whose proof frame signs an explicit `msg` is not approved. A transaction with a valid claim for another key is not approved.
