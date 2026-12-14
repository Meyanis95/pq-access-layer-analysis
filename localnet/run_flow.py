"""Run the test flow of paths/eoa-to-8141-via-7851 on a local chain (see README.md in this folder).
Prints PASS or FAIL per check and saves .cache/results.json. The ids are those of paths/eoa-to-8141-via-7851/test-flow.md."""
import json, sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import pq
PK, _ = pq.key(); KEY = F.keccak(PK)
pq_proof = lambda digest: PK + pq.sign(digest)
D1, _ = deploy(DELEGATE_RUNTIME); D2, _ = deploy(DELEGATE_RUNTIME)
print("delegates", hx(D1), hx(D2), "| claim key", hx(KEY))
def price(): return int(rpc("eth_gasPrice", []), 16) * 2 + 10**9      # enough to be included on a busy network
def stored_key(a): return rpc("eth_getStorageAt", [a.hex, "0x0", "latest"])
def set_delegate(d, atomic): return F.frame(F.SENDER, F.ATOMIC_BATCH_FLAG if atomic else 0, None, 40_000, 250_000, F.SET_DELEGATE_SELECTOR + d)
def call_self(data, ex=80_000, st=120_000): return F.frame(F.SENDER, 0, None, ex, st, data)
OUT = {"chain": CHAIN, "client": rpc("web3_clientVersion", []), "gas": {}}
def stage(name, fn):
    print("\n==", name)
    try: fn()
    except Exception as e: traceback.print_exc(); check("ERR", name, False, repr(e)[:200])

def variant_b():
    a = Account("b1"); a.fund(); m = F.keccak(b"permit-like message b1"); rec = a.ecrecover_input(m)
    check("B0", "plain account before", code(a.hex) == "0x" and ecrecover(rec).endswith(a.hex[2:]))
    raw, _ = frame_tx(a, [secp_frame(a), pq_frame(KEY, PK), verify_frame(), set_delegate(D1, True), call_self(SEL_SETKEY + KEY)],
                      [(0, a.secp_proof), (1, pq_proof)])
    rc, err = send(raw)
    check("B1", "migration transaction included, 5 frames succeed", rc and statuses(rc) == [1] * 5, err or str(statuses(rc)))
    OUT["gas"]["variant B migration"] = {"total": int(rc["gasUsed"], 16), "frames(exec,state)": gas(rc), "raw_bytes": len(raw)}
    check("B2", "code is 0xef0101 || delegate", code(a.hex) == "0xef0101" + D1.hex(), code(a.hex))
    check("B3", "delegate stores keccak256(pk)", stored_key(a) == hx(KEY), stored_key(a))
    to = "0x" + "00" * 18 + "b0b0"; before = int(rpc("eth_getBalance", [to, "latest"]), 16)
    raw, _ = frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, bytes.fromhex(to[2:]), 40_000, 250_000, b"", value=1)], [(0, pq_proof)])
    rc, err = send(raw)
    check("B4", "transfer signed by the new key only", rc and statuses(rc) == [1] * 3 and int(rpc("eth_getBalance", [to, "latest"]), 16) == before + 1, err or str(statuses(rc)))
    if rc: OUT["gas"]["transfer with one leanSPHINCS proof"] = {"total": int(rc["gasUsed"], 16), "frames(exec,state)": gas(rc), "raw_bytes": len(raw)}
    # after migration
    body = [nonce(a.addr), price(), 21000, bytes.fromhex(to[2:]), 1, b""]
    v, r, s = ecsign(a.priv, F.keccak(F.rlp(body + [CHAIN, 0, 0])))
    rc, err = send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))
    check("M1", "legacy transaction of the old key rejected", rc is None, err or "INCLUDED")
    check("M3", "ecrecover returns empty output for the old key", ecrecover(rec) == "0x", ecrecover(rec))
    raw, _ = frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, bytes.fromhex(to[2:]), 40_000, 250_000, b"", value=1)], [(0, a.secp_proof)])
    rc, err = send(raw)
    check("M6", "frame transaction with only the old key's proof not approved", rc is None, err or "INCLUDED")
    rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), call_self(SEL_SETKEY + F.keccak(b"another key"))], [(0, pq_proof)])[0])
    check("F6b", "setup a second time fails", rc and statuses(rc)[-1] == 0 and stored_key(a) == hx(KEY), err or str(statuses(rc)))
    try: r2 = pay(a.addr, 0, SEL_SETKEY + F.keccak(b"attacker key"), 300_000); st = r2["status"]
    except RuntimeError as e: st = "rejected: " + str(e)[:80]
    check("F6a", "setup from another account fails", st != "0x1" and stored_key(a) == hx(KEY), st)
    raw, _ = frame_tx(a, [pq_frame(KEY, PK), verify_frame(), call_self(SEL_RETIRE + bytes(12) + D2)], [(0, pq_proof)])
    rc, err = send(raw)
    check("M7", "rotation to a second delegate", rc and statuses(rc) == [1] * 3 and code(a.hex) == "0xef0101" + D2.hex(), err or code(a.hex))
    check("M7b", "the stored key survives rotation", stored_key(a) == hx(KEY), stored_key(a))

def failure_cases():
    to = bytes.fromhex("00" * 18 + "b0b0")
    a = Account("f1"); a.fund()
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), set_delegate(D1, True), call_self(SEL_SETKEY + KEY)], [(0, a.secp_proof)])[0])
    check("F1", "atomic batch: setup reverts, delegation undone", rc and code(a.hex) == "0x", (err or str(statuses(rc))) + " code " + code(a.hex))
    a = Account("f2"); a.fund()
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), set_delegate(D1, False), call_self(SEL_SETKEY + KEY)], [(0, a.secp_proof)])[0])
    stuck = rc and code(a.hex) == "0xef0101" + D1.hex() and int(stored_key(a), 16) == 0
    check("F2", "no atomic batch: setup reverts, account retired with no key stored", stuck, (err or str(statuses(rc))) + " code " + code(a.hex))
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, to, 40_000, 250_000, b"", value=1)], [(0, a.secp_proof)])[0])
    check("F2b", "that account still obeys the OLD key through the delegate's bootstrap", rc and statuses(rc) == [1] * 3, err or str(statuses(rc)))
    a = Account("f3"); a.fund(); empty = bytes.fromhex("00" * 17 + "0e0e0e")
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), set_delegate(empty, False)], [(0, a.secp_proof)])[0])
    check("F3", "protocol accepts a delegate that holds no code", rc and code(a.hex) == "0xef0101" + empty.hex(), err or code(a.hex))
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, to, 40_000, 250_000, b"", value=1)], [(0, a.secp_proof)])[0])
    check("F3b", "that account can no longer act", rc is None, err or "INCLUDED")
    a = Account("f7"); a.fund()
    r1 = frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, to, 40_000, 250_000, b"", value=1)], [(0, a.secp_proof)])[0]
    print("   info: plain account, default code, transfer:", (lambda x: (statuses(x[0]), int(x[0]["gasUsed"], 16)) if x[0] else x[1])(send(r1)))

def variant_a():
    a = Account("a1"); a.fund(); m = F.keccak(b"permit-like message a1"); rec = a.ecrecover_input(m)
    n = nonce(a.addr)
    v, r, s = ecsign(a.priv, F.keccak(b"\x05" + F.rlp([CHAIN, D1, n + 1])))
    body = [CHAIN, n, 10**9, price(), 500_000, a.addr, 0, b"", [], [[CHAIN, D1, n + 1, v, r, s]]]
    v2, r2, s2 = ecsign(a.priv, F.keccak(b"\x04" + F.rlp(body)))
    rc, err = send(b"\x04" + F.rlp(body + [v2, r2, s2]))
    check("A1", "EIP-7702 authorization installs 0xef0100 || delegate", rc and code(a.hex) == "0xef0100" + D1.hex(), err or code(a.hex))
    check("A1b", "ecrecover still returns the address while ECDSA-enabled", ecrecover(rec).endswith(a.hex[2:]), ecrecover(rec))
    raw, _ = frame_tx(a, [secp_frame(a), pq_frame(KEY, PK), verify_frame(), call_self(SEL_SETKEY + KEY)], [(0, a.secp_proof), (1, pq_proof)])
    rc, err = send(raw)
    check("A2", "key stored through the delegate's bootstrap", rc and statuses(rc) == [1] * 4 and stored_key(a) == hx(KEY), err or str(statuses(rc)))
    to = bytes.fromhex("00" * 18 + "b0b0")
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, to, 40_000, 250_000, b"", value=1)], [(0, a.secp_proof)])[0])
    check("A2b", "after the key is stored, the delegate refuses the old key's proof", rc is None, err or "INCLUDED")
    rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, to, 40_000, 250_000, b"", value=1)], [(0, pq_proof)])[0])
    check("A3", "transaction signed by the new key only", rc and statuses(rc) == [1] * 3, err or str(statuses(rc)))
    raw, _ = frame_tx(a, [pq_frame(KEY, PK), verify_frame(), call_self(SEL_RETIRE + bytes(12) + D1)], [(0, pq_proof)])
    rc, err = send(raw)
    check("A4", "SETSELFDELEGATE writes 0xef0101 || delegate", rc and statuses(rc) == [1] * 3 and code(a.hex) == "0xef0101" + D1.hex(), err or code(a.hex))
    if rc: OUT["gas"]["variant A retire (SETSELFDELEGATE)"] = {"total": int(rc["gasUsed"], 16), "frames(exec,state)": gas(rc)}
    check("A5", "ecrecover returns empty output after retirement", ecrecover(rec) == "0x", ecrecover(rec))

stage("failure cases (no leanSPHINCS signature needed)", failure_cases)
stage("variant B", variant_b)
stage("variant A", variant_a)
OUT["results"] = [{"id": i, "check": w, "pass": ok, "detail": d} for i, w, ok, d in RESULTS]
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "results.json"), "w"), indent=1)
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS))); print(json.dumps(OUT["gas"], indent=1))
