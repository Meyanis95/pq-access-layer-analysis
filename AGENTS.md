# Rules for entries

For people and agents. `tools/build.py` enforces the mechanical ones; the rest are checked in review.

## What each entry is

| Kind | File | Id | One entry is |
|---|---|---|---|
| Requirement | `requirements.md` | `W-5.1` | One thing one domain must do at one step, that a team can test |
| Risk | `risks.md` | `R-3` | One scenario where funds lock, funds are lost, a function is lost, the user is misled, or a transaction is stuck |
| Gap | `gaps.md` | `G-2` | One thing that has to exist and does not, specified well enough for its owner to build |
| Open question | `open-questions.md` | `Q-7` | One point no source settles, with who or what will settle it |
| Observation | `observations.md` | `O-1` | One thing an analysis of a real stack showed |

**Choosing an id.** Risks, gaps, questions and observations take the next free number. A requirement is `<letter>-<step>.<n>`: the letter of its domain, its step, and the next free number for that letter in that step. Ids are never reused; a removed entry leaves a hole.

## The form of an entry

Every kind has one file. An entry is a heading, a facts line, a few labelled lines, then its sections:

```
### <a id="G-2"></a>G-2 Classify an account and pre-check a delegate

`where: front-end-library` · `status: missing`

- **Blocks:** [W-1.1](requirements.md#W-1.1)
- **Exists in:** none found
- **Tracking:** none

**What is missing**

...
```

- The anchor in the heading is the id; link to an entry as `gaps.md#G-2`.
- Each file starts with a table of its entries (one per domain in `requirements.md`). A new entry gets a row; the checker compares ids and titles.
- Copy an existing entry of the same kind for the facts, lines and sections it needs. The checker rejects unknown facts, unknown values, a missing line or section, and a placeholder left in angle brackets.
- A risk's `steps` are step numbers of the path; **Prevented by** takes domain names (`wallet-interface`, `smart-contract`, `hardware-signer`, `tooling`, `apps`); **Patterns** takes pq-chain-analysis ids (`PQ-20`).
- Do not create one file per entry, and do not add a page when an existing one can hold the content.

## Stating a requirement

1. **One sentence, one check.** If it takes two unrelated tests to verify, it is two requirements.
2. **Exact terms.** Bytes, opcodes, addresses, gas values, function names. "Handle the new format" is not a requirement.
3. **Pick the status by what the text says.**
   - `eip`: the EIP states it. Either it defines a format or an instruction that the requirement restates, or it addresses this actor ("wallets should", "wallet code must", "the software that builds the transaction has to"). The entry has a **Source text** section that quotes the sentence, or says which table or code block it restates. Its **Source** line links the section at a commit, never at `master`.
   - `derived`: the EIP states a protocol rule, or addresses someone else (the owner, a node, a pool). That this actor must act on it is our reading. Link the section, and say in the body which part is the EIP's and which is ours.
   - `proposed`: ours. Do not phrase it as protocol fact.
   - When in doubt between two, take the weaker one.
4. **Re-read before citing.** Read the section at the commit you link before writing from it.
5. **`checkable` is honest.** `review` and `vectors` mean a team can do it today. `local` and `devnet` need a network. `no` means nothing can check it yet; link the gap.
6. **"How to check" gives steps and the expected result.** What to do, and what you should see if the requirement holds. Do not repeat the **Verify** line.
7. **UI rules are requirements of kind `ui-invariant`.** They describe what must always hold on screen, not a layout.
8. **Links go both ways.** A requirement that lists a gap is listed in that gap's **Blocks** line; a requirement that lists a question is listed in its **Affects** line. The checker enforces it.

## Stating a risk

- Describe the scenario as a sequence: state before, what the user or wallet does, what is lost.
- `loss` is the worst outcome if nobody prevents it.
- `Prevention` names the requirements that prevent it. A risk with no preventing requirement is a finding: add the requirement or an open question.
- Use the `PQ-n` pattern id from pq-chain-analysis when the scenario is one of theirs.

## Stating a gap

- Say what is missing and what it blocks.
- Give a proposed interface (function signatures, types) and pseudo-logic. If no interface can be proposed, say why.
- **Exists in** names what already covers part of it. Do not vouch for third-party code you have not read; say what you checked.
- `status`: `missing`, `in-progress` (with the pull request in **Tracking**), `available`.
- **Tracking:** none means nobody is known to be building it. Say so plainly; it is information.

## Stating an observation

- No team, product or person is named when the observation describes a failure, and no detail is given that identifies one. Describe the shape, not its owner.
- Each observation stands alone. Do not say "the same wallet" across observations: together they become a fingerprint.
- Do not name elsewhere in the repository what an observation leaves unnamed.
- Say how it was observed: static read, test, on-chain replay. Say if it was not confirmed by execution.
- **Leads to** lists the entries it produced or sharpened. An observation that changes nothing is not filed.
- The team concerned is told first. Per-team reports stay outside this repository.

## Sources

- Nothing from private conversations, calls or unpublished documents.
- Dates are absolute (`2026-12-13`).
- The scope is not final. When an EIP changes, update the commit in the affected entries and re-read the section; do not bump the commit alone.

## Adding a path

1. Create `paths/<path-id>/README.md` with one `## Step N. <title>` heading per step. Under each step, list its requirements with a link (`requirements.md#W-1.1`); the checker fails if one is missing. End with a section on what can be built today.
2. Add `wallet-guide.md` (what a wallet has to do) and `results.md` (what was run) beside it when there is something to put in them.
3. Add the requirements to `requirements.md`.

## Before proposing a change

```sh
python3 tools/build.py --selftest
python3 tools/build.py --check
python3 tools/flow.py --selftest
python3 tools/flow.py --check
```

All must pass. After a change to the frames of a path, run `python3 tools/flow.py --write` and include the fixtures.
