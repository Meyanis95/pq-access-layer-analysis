"""The public mempool rules of EIP-8141 (Validation Trace Rules), one transaction per rule.

Each probe is a frame transaction that is valid for consensus and breaks exactly one relay rule, sent from its own
migrated account. The script records what the node answers and whether the transaction is included. It does not judge:
a node may refuse it, pool it and never relay it, or include it itself. One control transaction breaks no rule.
Run after starting a chain (see README.md)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verified import *
OPS.update(TIMESTAMP=0x42, NUMBER=0x43, EXTCODESIZE=0x3b)
HELPER, _ = deploy(asm("0x00 SLOAD 0x00 MSTORE 0x20 0x00 RETURN"))   # a contract that reads its own storage
def variant(prelude):   # the test delegate with extra instructions at the start of its validation code
    assert SRC.count("  validate:\n") == 1; return deploy(asm(SRC.replace("  validate:\n", "  validate:\n    " + prelude + "\n")))[0]
PROBES = [   # id, the rule broken, extra validation code or None, execution and state limits of the VERIFY frame
    ("V0", "control: no rule broken", None, 60_000, 250_000),
    ("V1", "execution limits of the validation prefix above 100,000 (21,300 + 90,000)", None, 90_000, 250_000),
    ("V2", "state limits of the validation prefix above 500,000", None, 60_000, 600_000),
    ("V3", "TIMESTAMP in validation code", "TIMESTAMP POP", 60_000, 250_000),
    ("V4", "NUMBER in validation code", "NUMBER POP", 60_000, 250_000),
    ("V5", "GAS not followed by a call", "GAS POP", 60_000, 250_000),
    ("V6", "a storage read outside the sender: a call to a contract that reads its own storage", "0x00 0x00 0x00 0x00 0x%s GAS STATICCALL POP" % HELPER.hex(), 60_000, 250_000),
    ("V7", "EXTCODESIZE of an address that holds no code", "0x%s EXTCODESIZE POP" % ("5e" * 20), 60_000, 250_000),
]
only = os.environ.get("ONLY"); sent = []; to = Account("mp-to").addr
for ident, rule, prelude, ex, st in PROBES:
    if only and ident not in only.split(","): continue
    a = Account("mp-" + ident); a.fund(); dv = variant(prelude) if prelude else D
    rc, err = type4(a, SEL_MIGRATE + w32(dv) + PK + pq.sign(F.keccak(w32(CHAIN) + w32(a.addr)))); assert rc and rc["status"] == "0x1" and code(a.hex) == "0xef0101" + dv.hex(), (ident, err)
    raw = frame_tx(a, [pq_frame(KEY, PK), F.frame(F.VERIFY, F.APPROVE_EXECUTION_AND_PAYMENT, None, ex, st, b""), F.frame(F.SENDER, 0, to, 30_000, 200_000, b"", 1)], [(0, pqp)])[0]
    try: h = rpc("eth_sendRawTransaction", [hx(raw)]); answer = "accepted"
    except RuntimeError as e: h = None; answer = "refused: " + str(e)[:140]
    sent.append([ident, rule, h, answer, None]); print("%-3s sent  %s | %s" % (ident, rule, answer))
deadline = time.time() + int(os.environ.get("WAIT", "150"))
while time.time() < deadline and any(h and r is None for _, _, h, _, r in sent):
    for row in sent:
        if row[2] and row[4] is None:
            try: row[4] = rpc("eth_getTransactionReceipt", [row[2]])
            except RuntimeError: pass
    time.sleep(2)
print(); out = []
for ident, rule, h, answer, rc in sent:
    result = answer if not h else "accepted, included, frames %s" % statuses(rc) if rc else "accepted, not included after %s s" % os.environ.get("WAIT", "150")
    out.append({"id": ident, "rule": rule, "result": result}); print("%-3s %s\n      -> %s" % (ident, rule, result))
control = next((o for o in out if o["id"] == "V0"), None)
if control: check("V0", "the control transaction is included", "included, frames [1, 1, 1]" in control["result"], control["result"])
print("client:", rpc("web3_clientVersion", []))
json.dump(out, open(os.path.join(HERE, ".cache", "results-mempool-%d.json" % CHAIN), "w"), indent=1)
