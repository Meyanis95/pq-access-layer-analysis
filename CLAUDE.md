# Working in this repository

Read [AGENTS.md](AGENTS.md) first: it holds the rules for every entry.

- Run `python3 tools/build.py` after any change to an entry, and `python3 tools/build.py --selftest` after any change to the checker or the templates.
- Do not edit `docs/` or the lists between `<!-- requirements:step-N -->` markers by hand; they are generated.
- Read an EIP section at the commit you cite before writing a requirement from it. Do not write protocol details from memory.
- Choose `derived` over `eip` whenever the EIP states a rule but not this actor's duty.
- No team is named in an observation that describes a failure, and nothing comes from a private conversation.
