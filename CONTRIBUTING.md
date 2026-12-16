# Contributing

The repository improves through one loop: someone checks a real stack against the requirements, and what they learn changes an entry.

## What you can bring

| You found | File it as | Start from |
|---|---|---|
| A requirement that is wrong, unclear or untestable | A change to its entry | [requirements.md](requirements.md) |
| A step your team needs that is not listed | A new requirement | [requirements.md](requirements.md) |
| A way the migration can lock or lose funds, or mislead a user | A risk | [risks.md](risks.md) |
| A tool, library function or service that has to exist | A gap | [gaps.md](gaps.md) |
| A point the EIPs do not settle | An open question | [open-questions.md](open-questions.md) |
| What happened when you ran the path on your stack | An observation | [observations.md](observations.md) |
| A gap that is now filled, or a question that is now settled | A status change in its entry, with the link | The entry itself |

You do not need to write the entry yourself. An issue that says what you found, on which step, and how you saw it, is enough; a maintainer turns it into an entry.

## Running the analysis on your own stack

1. Read the path: [paths/eoa-to-8141-via-7851/README.md](paths/eoa-to-8141-via-7851/README.md).
2. Open your domain's section in [requirements.md](requirements.md). It starts with a table and then gives every requirement in full.
3. Start with the rows marked "today": they need no network. Copy the table and add a result column: met, not met, not applicable, or could not check (and why).
4. For each risk in [risks.md](risks.md), ask whether the scenario can happen with your product.
5. Send back whatever you are willing to share. A filled table is the most useful form. Nothing about your product is published here without your agreement, and what is published names no team (see "Stating an observation" in [AGENTS.md](AGENTS.md)). To share results privately, ask the maintainers through an issue for a contact, without putting the results in it.

Where and how to run things: [localnet/README.md](localnet/README.md). Some requirements cannot be checked on any network yet; they say so.

## Writing an entry

1. Copy an existing entry of the same kind in its file, and add a row to the table above it. Risks, gaps, questions and observations take the next free number. A requirement is `<letter>-<step>.<n>`: its domain letter, its step, the next free number for that letter in that step. Never reuse an id.
2. Fill the facts line, the lines under it and the sections. [AGENTS.md](AGENTS.md) has the rules.
3. Run:

   ```sh
   python3 tools/build.py --check
   ```

4. A new requirement is also listed under its step in the path's `README.md`; the checker says so if it is missing. Open a pull request.

## What a reviewer checks

- An `eip` requirement really is stated in the section it links, at that commit, for that actor. If the EIP states a rule and the duty is a reading, it is `derived`.
- A `proposed` requirement is not worded as protocol fact.
- A requirement can be tested by someone outside the team that wrote it.
- An observation names no team and gives no identifying detail when it describes a failure.
- Nothing comes from a private conversation.

## Disagreeing with a requirement

`derived` and `proposed` requirements are readings and suggestions, and this repository is not a standards body. If your wallet does it differently for a good reason, say so in an issue: the requirement gets rewritten, split into alternatives, or turned into an open question.
