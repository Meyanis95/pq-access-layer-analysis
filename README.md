# pq-access-layer-analysis

What wallets, apps and tools have to do so that users can move their accounts to post-quantum signatures on Ethereum (the [Hegotá](https://forkcast.org/upgrade/hegota) fork: [EIP-8141](https://eips.ethereum.org/EIPS/eip-8141), [EIP-7851](https://eips.ethereum.org/EIPS/eip-7851), [EIP-8151](https://eips.ethereum.org/EIPS/eip-8151)), as checks you can run.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/layers-dark.svg">
  <img src="assets/layers-light.svg" alt="Under the user, five layers with no written path yet: wallet interface, wallet contract, hardware signer, libraries and RPC, apps. Under them the protocol, being specified by core developers and live on the first Hegotá devnet.">
</picture>

Still WIP. Where things stand and what is left to do: [PM.md](PM.md).

## Use it

- **Start with the invariants:** [what must hold in any wallet](paths/eoa-to-8141-via-7851/invariants.md), thirteen rules, each with the run that shows what breaks without it.
- **What a user keeps:** [how value is held in contracts, and what happens to each on migration](paths/eoa-to-8141-via-7851/stakes.md), run against real mainnet code (USDC, Permit2, UNI, stETH, WETH, a Safe, two fixed-signer wallets).
- **Read the path:** [paths/eoa-to-8141-via-7851](paths/eoa-to-8141-via-7851/README.md). One migration, nine steps, what each domain must do and what can go wrong.
- **Check your stack:** open your domain's checklist in [docs/by-domain](docs/by-domain/) and fill it in.
- **Run it:** [localnet/](localnet/README.md) executes the migration on hegota-devnet-0 or on a local chain. Findings so far are in [PM.md](PM.md).
- **Tell us what breaks:** [CONTRIBUTING.md](CONTRIBUTING.md).

## What is here

| Path | Holds |
|---|---|
| `paths/` | The migration path, whether each step can be built today, and the flow to test against |
| `requirements/`, `risks/`, `gaps/`, `open-questions/`, `observations/` | One file per item. [docs/index.md](docs/index.md) lists them all |
| `docs/` | Generated: a checklist per domain |
| `localnet/` | Scripts and a test delegate to run the path on a chain |
| `tools/` | `build.py` checks every entry; `flow.py` is a reference encoder for frame transactions |

Each requirement says where it comes from (`eip`, `derived` or `proposed`) and whether it can be checked today. The rules for entries are in [AGENTS.md](AGENTS.md).

## Checks

```sh
python3 tools/build.py --check     # every entry is valid and docs/ is up to date
python3 tools/flow.py --selftest   # the encoder reproduces the official EIP-8141 vectors
```

Python 3.9 or newer, standard library only.

## Licence

[MIT](LICENSE). `fixtures/official/` is copied from ethereum/execution-specs (CC0-1.0).
