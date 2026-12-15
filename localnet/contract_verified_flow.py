"""Migration with no frame transaction and a proved key (X6), and isValidSignature after it (M5).
The verifier and the delegate are in verified.py. Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verified import *
# X6c first: a wrong signature
bad = Account("x6bad"); bad.fund(); sig = bytearray(pq.sign(F.keccak(w32(CHAIN) + w32(bad.addr)))); sig[100] ^= 1
rc, err = type4(bad, SEL_MIGRATE + w32(D) + PK + bytes(sig))
check("X6c", "one type 4 transaction with an invalid leanSPHINCS signature: reverts, no key stored, the key is not retired", rc and rc["status"] == "0x0" and int(slot0(bad), 16) == 0 and code(bad.hex) == "0xef0100" + D.hex(), (err or "status %s" % rc["status"]) + " code " + code(bad.hex)[:8])
# X6: the real one
a = Account("x6"); a.fund()
rc, err = type4(a, SEL_MIGRATE + w32(D) + PK + pq.sign(F.keccak(w32(CHAIN) + w32(a.addr))))
check("X6", "one type 4 transaction: delegate, verify the leanSPHINCS signature in contract code, store the key, SETSELFDELEGATE", rc and rc["status"] == "0x1" and code(a.hex) == "0xef0101" + D.hex() and slot0(a) == hx(KEY), err or "status %s gas %d" % (rc["status"], int(rc["gasUsed"], 16)))
to = Account("x6to").addr; before = int(rpc("eth_getBalance", [hx(to), "latest"]), 16)
rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, to, 30_000, 200_000, b"", 1)], [(0, pqp)])[0])
check("X6b", "where frames exist, the account then sends a frame transaction with the new key only", rc and statuses(rc) == [1] * 3 and int(rpc("eth_getBalance", [hx(to), "latest"]), 16) == before + 1, err or str(statuses(rc)))
# M5: ERC-1271
h = F.keccak(b"pq-access-layer-analysis message"); blob = PK + pq.sign(h)
cd = lambda hh: {"to": a.hex, "data": hx(SEL_1271 + hh + w32(0x40) + w32(len(blob)) + blob + bytes(14))}
def ask(hh):
    try: return rpc("eth_call", [cd(hh), "latest"])
    except RuntimeError as e: return "reverted"
check("M5", "isValidSignature with a signature of the new key returns 0x1626ba7e", ask(h) == hx(SEL_1271 + bytes(28)), ask(h)[:12])
check("M5b", "isValidSignature for another hash with the same signature is refused", ask(F.keccak(b"other")) == "reverted")
try: print("   gas of an isValidSignature call (eth_estimateGas):", int(rpc("eth_estimateGas", [cd(h)]), 16))
except RuntimeError as e: print("   eth_estimateGas:", e)
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-contract-verified-%d.json" % CHAIN), "w"), indent=1)
