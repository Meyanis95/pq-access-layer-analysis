# Running the test flow on a chain

These scripts execute the [test flow](../paths/eoa-to-8141-via-7851/results.md#flow) of the path against hegota-devnet-0 or a node you run yourself. They are test code: keys are derived from fixed strings, and the delegate is the smallest contract that makes the flow run. Do not use any of it for real funds.

## 1. Pick a network

**hegota-devnet-0**, the shared devnet with the Hegotá account scope, live since 2026-12-14:

| | |
|---|---|
| RPC | `https://rpc.hegota-devnet-0.ethpandaops.io` (chain id 705632405; answers come from several clients) |
| Faucet | <https://faucet.hegota-devnet-0.ethpandaops.io> |
| Explorer | <https://dora.hegota-devnet-0.ethpandaops.io> |
| Spec | <https://notes.ethereum.org/@ethpandaops/hegota-devnet-0> |

**Or a local chain:** one execution client in developer mode, built from its `hegota-devnet-0` branch. No Docker, no consensus client; chain id 1337, the fork active from block 0, one funded account.

```sh
git clone --depth 1 --branch hegota-devnet-0 https://github.com/ethereum/go-ethereum
cd go-ethereum && go build -o geth-hegota ./cmd/geth
./geth-hegota --dev --dev.gaslimit 100000000 --datadir ./data --http --http.api eth,net,web3,debug,txpool
```

Other public testnets with frame transactions run an earlier format (see [R-12](../risks.md#R-12)); do not test against them.

## 2. Get the reference signer

```sh
git clone https://github.com/ethereum/lean-sphincs localnet/.cache/lean-sphincs
git -C localnet/.cache/lean-sphincs checkout e03316dff00781c6e11a9ddaba15d3f6b63a87d5
```

## 3. Run

```sh
python3 localnet/run_flow.py          # RPC_URL defaults to http://127.0.0.1:8545
```

On a shared network there is no unlocked account, so the scripts pay from a key of your own:

```sh
export RPC_URL=https://rpc.hegota-devnet-0.ethpandaops.io FUNDER=1 FUND_ETH=0.6 MAX_FEE_ETH=0.1
python3 localnet/lib.py               # creates .cache/funder.key and prints its address: fund it from the faucet
python3 localnet/run_flow.py
```

A full run on the devnet used about 3.5 ETH at 30 gwei and took a quarter of an hour. The runs that copy mainnet contracts deploy up to 37 million gas per contract: with `FUND_ETH=0.06 MAX_FEE_ETH=0.03 PAY_GAS_GWEI=2.2` (the gas price of the day) one of them cost 0.15 to 0.3 ETH.

The first run generates a leanSPHINCS key (about two minutes in pure Python) and caches it in `localnet/.cache/`. Each signature takes about 20 seconds; a full run needs seven. It prints one line per check and the gas of the main transactions.

## What is here

| File | Holds |
|---|---|
| `lib.py` | RPC calls, secp256k1 signing, a small assembler, transaction builders, and the test delegate |
| `pq.py` | The reference leanSPHINCS signer, with a cache |
| `run_flow.py` | The checks: variant B, variant A, after migration, cases that must fail |
| `eip8151_flow.py` | EIP-8151 through a signature-checking contract: fixed gas, before and after migration, vouching |
| `contract_verified_flow.py` | Migration with no frame transaction and a key proved in contract code, then `isValidSignature`. Needs Foundry to compile the lean-sphincs verifier, and a block gas limit above 18 million (`--dev.gaslimit` on a local chain) |
| `user_assets_flow.py` | A user with 100 USDC in the real USDC contract migrates and moves it |
| `mainnet_contracts_flow.py` | `permit` on real UNI, USDC, Permit2 and stETH, with a plain and a migrated signer |
| `stakes_flow.py` | A Safe 1.4.1, two fixed-signer wallets, WETH, a contract that pays only callers without code, a payment channel that needs the holder's signature, an ERC-721 and an ERC-1155, and a pending permit, before and after their signers migrate |
| `prefix_flow.py` | Optimism's bridge and portal, which recognise a delegated account by the prefix `0xef0100`, called by a migrated account |
| `message_flow.py` | What one leanSPHINCS signature is good for: a message, a transaction proof, and `isValidSignature` by `eth_call` |
| `pq_contracts_flow.py` | The migration with the account and migrator of argotorg/pq-contracts, as published. Needs that repository cloned into `.cache/` (the script says how) |
| `mempool_flow.py` | One transaction per public mempool rule, and what the node answers |
| `mainnet.py`, `verified.py` | Shared: copy a mainnet contract to the test chain (`MAINNET_RPC`); the Solidity verifier and the delegate that calls it |
| `other_chains_flow.py` | Outside the main path: `SETSELFDELEGATE` from an account that is not delegated, migration with no frame transaction, two changes of delegate in one transaction |

## The test delegate

Written in assembly in `lib.py` (`DELEGATE_SRC`), 146 bytes. It shows the new instructions in use:

- **Validation** (called by the entry point in a `VERIFY` frame): reads the stored key; approves if `HASCLAIM(LEANSPHINCS_VERIFIER, key, TXPARAM(0x08))` holds.
- **Bootstrap:** while no key is stored, it approves on the account's own secp256k1 claim. This is one answer to [Q-13](../open-questions.md#Q-13), and [O-7](../observations.md#O-7) shows its cost.
- **`setKey(bytes32)`:** only from the account itself, only once, only with a leanSPHINCS claim for that key.
- **`retireEcdsa(address)`:** only from the account itself; executes `SETSELFDELEGATE`.

It has no `isValidSignature`, no second key, no recovery, and no check on the address it retires to.

## Results so far

Summarised in [PM.md](../PM.md). Each script writes its results to `localnet/.cache/`, which git ignores.
