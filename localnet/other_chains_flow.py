"""Scenarios outside the main path: SETSELFDELEGATE from an account that is not delegated, a migration with
no frame transaction (what a chain without EIP-8141 allows), and two changes of delegate in one transaction.
Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import pq
OPS.update(DELEGATECALL=0xf4, GAS=0x5a)
PK, _ = pq.key(); KEY = F.keccak(PK); pqp = lambda d: PK + pq.sign(d)
D1, _ = deploy(DELEGATE_RUNTIME); D2, _ = deploy(DELEGATE_RUNTIME); D3, _ = deploy(DELEGATE_RUNTIME)
# X1. SETSELFDELEGATE executed by a regular contract, directly and through DELEGATECALL
direct, _ = deploy(asm(f"0x{D1.hex()} SETSELFDELEGATE"))
viadc, _ = deploy(asm(f"0x00 0x00 0x00 0x00 0x{direct.hex()} GAS DELEGATECALL ISZERO @fail JUMPI STOP fail: 0x00 0x00 REVERT"))
for i, name, c in (("X1", "regular contract executes SETSELFDELEGATE", direct), ("X1b", "regular contract DELEGATECALLs code that executes it", viadc)):
    rc = pay(c, 0, b"", 200_000); check(i, name + ": halts, code unchanged", rc["status"] == "0x0" and not code(c).startswith("0xef01"), "status %s" % rc["status"])
# X2. no frames at all: one EIP-7702 transaction installs the delegation and retires the key
a = Account("x2"); a.fund(); n = nonce(a.addr)
v, r, s = ecsign(a.priv, F.keccak(b"\x05" + F.rlp([CHAIN, D1, n + 1])))
body = [CHAIN, n, 10**9, int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 500_000, a.addr, 0, SEL_RETIRE + bytes(12) + D1, [], [[CHAIN, D1, n + 1, v, r, s]]]
v2, r2, s2 = ecsign(a.priv, F.keccak(b"\x04" + F.rlp(body))); rc, err = send(b"\x04" + F.rlp(body + [v2, r2, s2]))
check("X2", "one type 4 transaction: delegate, then SETSELFDELEGATE, no frame transaction involved", rc and rc["status"] == "0x1" and code(a.hex) == "0xef0101" + D1.hex(), (err or "status %s gas %d" % (rc["status"], int(rc["gasUsed"], 16))) + " code " + code(a.hex)[:12])
check("X3", "that account has no key stored (the test delegate's setup needs a claim, which only a frame transaction carries)", int(rpc("eth_getStorageAt", [a.hex, "0x0", "latest"]), 16) == 0)
# X4. two changes of delegate in one transaction
b = Account("x4"); b.fund()
rc, err = send(frame_tx(b, [secp_frame(b), pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, F.ATOMIC_BATCH_FLAG, None, 40_000, 250_000, F.SET_DELEGATE_SELECTOR + D1), F.frame(F.SENDER, 0, None, 80_000, 120_000, SEL_SETKEY + KEY)], [(0, b.secp_proof), (1, pqp)])[0])
assert rc and code(b.hex) == "0xef0101" + D1.hex(), err
rc, err = send(frame_tx(b, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, None, 60_000, 0, SEL_RETIRE + bytes(12) + D2), F.frame(F.SENDER, 0, None, 60_000, 0, SEL_RETIRE + bytes(12) + D3)], [(0, pqp)])[0])
check("X4", "two SETSELFDELEGATE calls in one transaction, in two frames: ends on the second delegate named", rc and statuses(rc) == [1] * 4 and code(b.hex) == "0xef0101" + D3.hex(), (err or str(statuses(rc))) + " code ends " + code(b.hex)[-8:])
check("X5", "the stored key survives both changes", rpc("eth_getStorageAt", [b.hex, "0x0", "latest"]) == hx(KEY))
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "results-other-chains-%d.json" % CHAIN), "w"), indent=1)
