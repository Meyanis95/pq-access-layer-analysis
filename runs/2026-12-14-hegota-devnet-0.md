# Run of 2026-12-14: the test flow on hegota-devnet-0

The same flow as the [local run](2026-12-14-local-geth.md), on the shared devnet, a few hours after it started.

| | |
|---|---|
| Network | hegota-devnet-0, chain id 705632405, genesis 2026-12-14 11:19 UTC |
| RPC | `https://rpc.hegota-devnet-0.ethpandaops.io`, load-balanced; nodes running erigon, reth and Nimbus answered during the run |
| Scripts | [`localnet/run_flow.py`](../localnet/run_flow.py) with a key funded from the faucet (`FUNDER=1`) |
| Result | All 24 checks as expected, over three passes |

Three passes were needed because the scripts first broke on differences between clients (below). Variant A passed twice, the failure cases once in full, variant B and the checks after migration once in full.

## Results

| Group | Checks | Result |
|---|---|---|
| Variant B, one transaction | B0 to B4 | As expected |
| Variant A, staged | A1, A1b, A2, A2b, A3, A4, A5 | As expected |
| After migration | M1, M3, M6, M7, M7b | As expected, with a difference on M1 (below) |
| Cases that must fail | F1, F2, F2b, F3, F3b, F6a, F6b | As expected, with a difference on F3b (below) |

## Gas

Identical to the local run, to the unit: 532,054 for the variant B migration, 385,056 for a transfer with one leanSPHINCS proof, 386,144 for the `SETSELFDELEGATE` transaction, 27,161 for a transfer with a secp256k1 proof. The clients that built these blocks agree with go-ethereum on gas.

Gas price on the devnet that day: 30 gwei.

## What the devnet showed that one local client could not

1. **Clients return frame receipts in different shapes.** The same receipt, fetched 14 times through the load-balanced RPC: 12 answers had frame receipts with `status`, `gasUsed`, `stateGasUsed`, `logs`; 2 also had `executionGasUsed`. A third shape, where `gasUsed` is not a hex string, broke the script once and was not captured. See [O-9](../observations/O-9.md).
2. **Clients disagree on what enters the pool.** Two transactions that can never be valid were refused at submission by the local go-ethereum node, and accepted by a devnet node, which returned a hash and never included them:
   - a frame transaction from an account whose delegate holds no code (F3b);
   - a legacy transaction signed by a retired key (M1), which EIP-7851 says pools must reject.

   Asked ten times, the RPC reported the first as pending five times and unknown five times. See [O-10](../observations/O-10.md).

## Limits

- We do not know which client produced each block or answered each call; the RPC does not say per request.
- One day, a few hours after genesis. The clients' branches are still moving.
- The third receipt shape is inferred from an error, not observed directly.
- The public mempool rules were exercised only through what our transactions happened to do; no transaction was built to probe each rule.
