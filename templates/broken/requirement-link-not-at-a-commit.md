---
id: T-6.1
title: "Encode the type 0x06 payload exactly"
path: eoa-to-8141-via-7851
step: 6
domain: tooling
kind: rule
status: eip
variant: both
source: "EIP-8141, Constraints"
source_url: "https://eips.ethereum.org/EIPS/eip-8141#constraints"
verify: "Vectors `transaction_hash_vectors.json` and tests `test_static_validity.py` in https://github.com/ethereum/execution-specs/tree/devnets/hegota/0/tests/bogota/eip8141_frame_transactions"
checkable: vectors
risks: [R-12]
gaps: [G-3]
questions: []
---

## Requirement

The library encodes a frame transaction as the type byte `0x06` followed by the RLP payload below, and rejects a transaction that breaks a static constraint.

## Source text

The encoding and the constraints below restate the section's `Payload Encoding` block and its `Constraints` code. Nothing is added.

## Detail

```
[chain_id, nonce_keys, nonce, sender, frames, fees, blob_versioned_hashes]
frames = [[mode, flags, target, limits, value, data], ...]
limits = [execution, state]
fees   = [max_fee, max_priority_fee_per_gas]
```

- `nonce_keys` is the empty list. `sender` is 20 bytes. Between 1 and 64 frames.
- Proof frames come first. A proof frame has `flags`, `value` and `limits.state` equal to zero, and `data` of at least 64 bytes with a non-zero first word.
- `value` is non-zero only on a `SENDER` frame.
- A frame that may approve execution has a null target or `tx.sender` as target.
- `max_fee` is a total in wei covering execution, state and blob gas, not a price per gas.

## How to check

The library reproduces every vector of the file byte for byte.
