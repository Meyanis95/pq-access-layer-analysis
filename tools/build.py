#!/usr/bin/env python3
"""Check the entries of the repo and every link between its pages.

    python3 tools/build.py --check      check everything (the default)
    python3 tools/build.py --selftest   prove the rules reject broken entries

Entries live in five files at the root: requirements.md, risks.md, gaps.md, open-questions.md, observations.md.
Nothing is generated. Standard library only. The rules are described in AGENTS.md.
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAINS = {"W": "wallet-interface", "C": "smart-contract", "H": "hardware-signer", "T": "tooling", "A": "apps"}
SOURCE_URL = re.compile(r"https://github\.com/ethereum/EIPs/blob/[0-9a-f]{7,40}/EIPS/eip-\d+\.md#[a-z0-9-]+")
REQ, OTHER = r"[WCHTA]-\d+\.\d+", r"[RGQO]-\d+"
# file -> id pattern, allowed values of the facts line, lines that must be there, bold sections that must be there
KINDS = {
    "requirements.md": dict(pattern=REQ, lines=["Source", "Verify"], sections=["How to check"], facts=dict(
        step=None, kind={"rule", "ui-invariant"}, status={"eip", "derived", "proposed"}, variant={"A", "B", "both"},
        checkable={"review", "vectors", "local", "devnet", "no"})),
    "risks.md": dict(pattern=r"R-\d+", lines=["Source"], sections=["Scenario", "Prevention"], facts=dict(
        loss={"funds-locked", "funds-lost", "function-lost", "user-misled", "transaction-stuck"}, steps=None)),
    "gaps.md": dict(pattern=r"G-\d+", lines=["Exists in", "Tracking"], sections=["What is missing", "Proposed interface", "Pseudo-logic"], facts=dict(
        where={"front-end-library", "wallet-sdk", "compiler", "node-rpc", "indexer", "contract-library", "signer-library", "infrastructure"},
        status={"missing", "in-progress", "available"})),
    "open-questions.md": dict(pattern=r"Q-\d+", lines=["Settled by"], sections=["Question", "Why it matters"], facts=dict(status={"open", "settled"})),
    "observations.md": dict(pattern=r"O-\d+", lines=[], sections=["Observed", "Consequence"], facts=dict(
        date=None, domain=set(DOMAINS.values()), kind={"failed-scenario", "missing-tool", "unclear-requirement", "works"})),
}
PAIRS = (("Linked", "Blocks", r"G-\d+"), ("Linked", "Affects", r"Q-\d+"))   # a requirement's line, the other side's line, the other side's ids
ID_TOKEN = re.compile(r"(?<![\w#/-])(%s|%s)(?![\w.-]*\.(?:md|py))(?![\w-])" % (REQ, OTHER))
HEADING = re.compile(r'^### <a id="([^"]+)"></a>(\S+) (.+)$', re.M)


def pages(root=ROOT):
    skip = {".git", "node_modules", "runs", ".cache"}
    return {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in sorted(root.rglob("*.md")) if not skip & set(p.relative_to(root).parts)}


def entries_of(name, text):
    """Split one of the five files into entries: id -> dict(title, facts, lines, body, domain, file)."""
    spec, out, problems = KINDS[name], {}, []
    marks = list(HEADING.finditer(text))
    for n, m in enumerate(marks):
        anchor, ident, title = m.groups()
        body = text[m.end():marks[n + 1].start() if n + 1 < len(marks) else len(text)]
        body = re.split(r"^## ", body, flags=re.M)[0]
        where = "%s: %s" % (name, ident)
        if anchor != ident:
            problems.append("%s: the anchor is %r" % (where, anchor))
        if not re.fullmatch(spec["pattern"], ident):
            problems.append("%s: the id does not match the form %s" % (where, spec["pattern"]))
        if ident in out:
            problems.append("%s: the id is used twice" % where)
        f = re.search(r"^(`[^`\n]+`(?: · `[^`\n]+`)*)$", body, re.M)
        facts = dict(t.strip("`").split(": ", 1) for t in f.group(1).split(" · ") if ": " in t) if f else {}
        for key, allowed in spec["facts"].items():
            if key not in facts:
                problems.append("%s: the facts line has no '%s'" % (where, key))
            elif allowed and facts[key] not in allowed:
                problems.append("%s: %s is %r, expected one of: %s" % (where, key, facts[key], ", ".join(sorted(allowed))))
        for key in set(facts) - set(spec["facts"]):
            problems.append("%s: unknown fact '%s'" % (where, key))
        lines = dict(re.findall(r"^- \*\*([^*:]+):\*\* (.*)$", body, re.M))
        for key in spec["lines"]:
            if not lines.get(key, "").strip():
                problems.append("%s: no '- **%s:**' line" % (where, key))
        for section in spec["sections"]:
            s = re.search(r"^\*\*%s\*\*[ \t]*\n(.*?)(?=^\*\*[^*\n]+\*\*[ \t]*$|\Z)" % re.escape(section), body, re.M | re.S)
            if not s or not s.group(1).strip():
                problems.append("%s: section '**%s**' is missing or empty" % (where, section))
        if re.search(r"^<[^>\n]*>\s*$", re.sub(r"```.*?```", "", body, flags=re.S), re.M):
            problems.append("%s: a template placeholder in angle brackets is left" % where)
        domain = re.findall(r'^## <a id="([^"]+)"></a>', text[:m.start()], re.M)
        out[ident] = dict(title=title.strip(), facts=facts, lines=lines, body=body, domain=domain[-1] if domain else None, file=name)
        if name == "requirements.md" and re.fullmatch(REQ, ident):
            if DOMAINS[ident[0]] != out[ident]["domain"]:
                problems.append("%s: the letter %s means %s, but the entry is under %s" % (where, ident[0], DOMAINS[ident[0]], out[ident]["domain"]))
            if ident.split("-")[1].split(".")[0] != facts.get("step"):
                problems.append("%s: the id says step %s, the facts line says %s" % (where, ident.split("-")[1].split(".")[0], facts.get("step")))
            url = re.search(r"\((https?://[^)]+)\)", lines.get("Source", ""))
            if facts.get("status") in ("eip", "derived") and not (url and SOURCE_URL.fullmatch(url.group(1))):
                problems.append("%s: status '%s' needs a Source link of the form https://github.com/ethereum/EIPs/blob/<commit>/EIPS/eip-N.md#<section>" % (where, facts.get("status")))
            if facts.get("status") == "eip" and not re.search(r"^\*\*Source text\*\*[ \t]*\n\s*\S", body, re.M):
                problems.append("%s: status 'eip' needs a '**Source text**' section" % where)
        if name == "observations.md" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", facts.get("date", "")):
            problems.append("%s: date must be YYYY-MM-DD" % where)
    # the table at the top of the file, or of the domain, lists every entry with its title
    rows = dict(re.findall(r"^\| \[([^\]]+)\]\(#[^)]+\) \| ([^|]+?) \|", text, re.M))
    for ident, e in out.items():
        if rows.get(ident) != e["title"]:
            problems.append("%s: %s is missing from the table, or its title differs there" % (name, ident))
    for ident in set(rows) - set(out):
        problems.append("%s: the table lists %s, which has no entry" % (name, ident))
    return out, problems


def slug(heading):
    return re.sub(r"[^\w\- ]", "", re.sub(r"<[^>]+>|`", "", heading).strip().lower()).replace(" ", "-")


def check(texts):
    entries, problems = {}, []
    for name in KINDS:
        if name not in texts:
            problems.append("%s is missing" % name)
            continue
        found, more = entries_of(name, texts[name])
        problems += more
        entries.update(found)
    listed = lambda e, line: re.findall(r"\[([^\]]+)\]", e["lines"].get(line, ""))
    # a link between a requirement and a gap or a question is written on both sides
    for near, far, pattern in PAIRS:
        for ident, e in entries.items():
            if e["file"] == "requirements.md":
                for other in (o for o in listed(e, near) if re.fullmatch(pattern, o)):
                    if other in entries and ident not in listed(entries[other], far):
                        problems.append("%s lists %s, but %s does not list %s in '%s'" % (ident, other, other, ident, far))
            elif re.fullmatch(pattern, ident):
                for other in listed(e, far):
                    if other in entries and ident not in listed(entries[other], near):
                        problems.append("%s lists %s in '%s', but %s does not list %s" % (ident, other, far, other, ident))
    # every id named anywhere exists; every relative link lands on a file and an anchor that exist
    anchors = {name: set(re.findall(r'<a id="([^"]+)"', t)) | {slug(h) for h in re.findall(r"^#+ (.+)$", t, re.M)} for name, t in texts.items()}
    for name, text in texts.items():
        for token in sorted(set(ID_TOKEN.findall(text))):
            if token not in entries:
                problems.append("%s: refers to %s, which does not exist" % (name, token))
        for target in sorted(set(re.findall(r"\]\(([^)\s]+)\)", text))):
            if re.match(r"[a-z]+:", target):
                continue
            f, _, anchor = target.partition("#")
            dest = os.path.normpath(os.path.join(os.path.dirname(name), f)) if f else name
            if not (dest in texts or (ROOT / dest).exists()):
                problems.append("%s: link to %s, which does not exist" % (name, target))
            elif anchor and dest in texts and anchor not in anchors[dest]:
                problems.append("%s: link to %s: no such anchor in %s" % (name, target, dest))
    # every requirement is listed under its step in the path's README; every step a risk names exists there
    for name, text in texts.items():
        if re.fullmatch(r"paths/[^/]+/README\.md", name):
            steps = {n: body for n, body in re.findall(r"^## Step (\d+)\.(.*?)(?=^## |\Z)", text, re.M | re.S)}
            for ident, e in entries.items():
                if e["file"] == "requirements.md" and "#%s)" % ident not in steps.get(e["facts"].get("step"), ""):
                    problems.append("%s: step %s does not list %s" % (name, e["facts"].get("step"), ident))
                if e["file"] == "risks.md":
                    for step in filter(None, re.split(r",\s*", e["facts"].get("steps", ""))):
                        if step not in steps:
                            problems.append("%s names step %s, which %s does not have" % (ident, step, name))
    return entries, problems


def selftest():
    texts = pages()
    if check(texts)[1]:
        return ["the repository itself does not pass: run --check first"]

    def broken(name, old, new, expect):
        t = dict(texts)
        if old not in t[name]:
            return "selftest case out of date: %r is not in %s" % (old, name)
        t[name] = t[name].replace(old, new, 1)
        got = check(t)[1]
        return None if any(expect in p for p in got) else "not rejected: %s (%r -> %r)" % (expect, old, new)

    first = HEADING.search(texts["requirements.md"]).group(2)
    cases = [
        ("requirements.md", "`status: derived`", "`status: likely`", "status is 'likely'"),
        ("requirements.md", "`checkable: review`", "`checkable: soon`", "checkable is 'soon'"),
        ("requirements.md", "**How to check**", "**How to test**", "section '**How to check**' is missing"),
        ("requirements.md", '<a id="%s"></a>%s ' % (first, first), '<a id="A-99.1"></a>A-99.1 ', "the letter A means apps"),
        ("requirements.md", "/blob/2a8d5a46/", "/blob/master/", "needs a Source link"),
        ("requirements.md", "[G-1](gaps.md#G-1)", "[G-2](gaps.md#G-2)", "does not list"),
        ("gaps.md", "`status: missing`", "`status: wanted`", "status is 'wanted'"),
        ("gaps.md", "**Pseudo-logic**", "**Logic**", "section '**Pseudo-logic**' is missing"),
        ("risks.md", "`loss: funds-locked`", "`loss: bad`", "loss is 'bad'"),
        ("observations.md", "`date: 2026-", "`date: 26-", "date must be YYYY-MM-DD"),
        ("README.md", "(PM.md)", "(PMM.md)", "which does not exist"),
        ("PM.md", "gaps.md#G-10", "gaps.md#G-999", "no such anchor"),
        ("gaps.md", '### <a id="G-2"></a>G-2 ', '### <a id="G-1"></a>G-1 ', "used twice"),
    ]
    return [r for r in (broken(*c) for c in cases) if r]


def main():
    if "--selftest" in sys.argv:
        problems = selftest()
        for p in problems:
            print(p)
        print("selftest: %s" % ("failed" if problems else "the rules reject every broken case"))
        return 1 if problems else 0
    entries, problems = check(pages())
    for p in problems:
        print(p)
    count = lambda name: sum(e["file"] == name for e in entries.values())
    print("checked: %d requirements, %d risks, %d gaps, %d questions, %d observations, and every link"
          % tuple(count(n) for n in KINDS))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
