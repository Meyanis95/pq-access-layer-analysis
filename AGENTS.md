# Rules for entries

For people and agents. `tools/build.py` enforces the mechanical ones; the rest are checked in review.

## What each entry is

| Kind | Folder | Id | One file is |
|---|---|---|---|
| Requirement | `requirements/` | `W-5.1` | One thing one domain must do at one step, that a team can test |
| Risk | `risks/` | `R-3` | One scenario where funds lock, funds are lost, a function is lost, the user is misled, or a transaction is stuck |
| Gap | `gaps/` | `G-2` | One thing that has to exist and does not, specified well enough for its owner to build |
| Open question | `open-questions/` | `Q-7` | One point no source settles, with who or what will settle it |
| Observation | `observations/` | `O-1` | One thing an analysis of a real stack showed |

**Choosing an id.** Risks, gaps, questions and observations take the next free number. A requirement is `<letter>-<step>.<n>`: the letter of its domain, its step, and the next free number for that letter in that step. Ids are never reused; a removed entry leaves a hole.

## The header

The block between the two `---` lines is one `key: value` per line.

- A value is a bare token (`review`, `W-5.1`), a string in double quotes, or a list in square brackets (`[R-1, R-2]`).
- Put any value with spaces or punctuation in double quotes. The checker insists on it where it matters, so that GitHub shows the header as a table.
- Unknown keys are rejected. So are template placeholders left in angle brackets.
- Allowed values are listed in the templates. `steps` takes step numbers of the path; `who_prevents` takes domain names (`wallet-interface`, `smart-contract`, `hardware-signer`, `tooling`, `apps`); `patterns` takes pq-chain-analysis ids (`PQ-20`).

## Stating a requirement

1. **One sentence, one check.** If it takes two unrelated tests to verify, it is two requirements.
2. **Exact terms.** Bytes, opcodes, addresses, gas values, function names. "Handle the new format" is not a requirement.
3. **Pick the status by what the text says.**
   - `eip`: the EIP states it. Either it defines a format or an instruction that the requirement restates, or it addresses this actor ("wallets should", "wallet code must", "the software that builds the transaction has to"). The file has a `## Source text` section that quotes the sentence, or says which table or code block it restates. `source_url` links the section at a commit, never at `master`.
   - `derived`: the EIP states a protocol rule, or addresses someone else (the owner, a node, a pool). That this actor must act on it is our reading. Link the section, and say in the body which part is the EIP's and which is ours.
   - `proposed`: ours. Do not phrase it as protocol fact.
   - When in doubt between two, take the weaker one.
4. **Re-read before citing.** Read the section at the commit you link before writing from it.
5. **`checkable` is honest.** `review` and `vectors` mean a team can do it today. `local` and `devnet` need a network. `no` means nothing can check it yet; link the gap.
6. **"How to check" gives steps and the expected result.** What to do, and what you should see if the requirement holds. Do not repeat the `verify` line.
7. **UI rules are requirements of kind `ui-invariant`.** They describe what must always hold on screen, not a layout.
8. **Links go both ways.** A requirement that lists a gap is listed in that gap's `blocks`; a requirement that lists a question is listed in its `affects`. The checker enforces it.

## Stating a risk

- Describe the scenario as a sequence: state before, what the user or wallet does, what is lost.
- `loss` is the worst outcome if nobody prevents it.
- `Prevention` names the requirements that prevent it. A risk with no preventing requirement is a finding: add the requirement or an open question.
- Use the `PQ-n` pattern id from pq-chain-analysis when the scenario is one of theirs.

## Stating a gap

- Say what is missing and what it blocks.
- Give a proposed interface (function signatures, types) and pseudo-logic. If no interface can be proposed, say why.
- `exists_in` names what already covers part of it. Do not vouch for third-party code you have not read; say what you checked.
- `status`: `missing`, `in-progress` (with the pull request in `tracking`), `available`.
- `tracking: none` means nobody is known to be building it. Say so plainly; it is information.

## Stating an observation

- No team, product or person is named when the observation describes a failure, and no detail is given that identifies one. Describe the shape, not its owner.
- Each observation stands alone. Do not say "the same wallet" across observations: together they become a fingerprint.
- Do not name elsewhere in the repository what an observation leaves unnamed.
- Say how it was observed: static read, test, on-chain replay. Say if it was not confirmed by execution.
- `leads_to` lists the entries it produced or sharpened. An observation that changes nothing is not filed.
- The team concerned is told first. Per-team reports stay outside this repository.

## Sources

- Nothing from private conversations, calls or unpublished documents.
- Dates are absolute (`2026-12-13`).
- The scope is not final. When an EIP changes, update the commit in the affected entries and re-read the section; do not bump the commit alone.

## Adding a path

1. Create `paths/<path-id>/README.md` with one `## Step N. <title>` heading per step and, under each, the marker pair:

   ```
   <!-- requirements:step-N -->
   <!-- /requirements -->
   ```

   `tools/build.py` fills the list between the markers, and fails if a step has none. Write the narrative around it by hand.
2. Add `paths/<path-id>/implementable.md`.
3. Add the requirements with `path: <path-id>`.

## Before proposing a change

```sh
python3 tools/build.py --selftest
python3 tools/build.py
python3 tools/flow.py --selftest
python3 tools/flow.py --check
```

All must pass. After a change to the frames of a path, run `python3 tools/flow.py --write` and include the fixtures. The second command rewrites `docs/` and the lists in each path's README; include those files in the change.
