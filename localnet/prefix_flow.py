"""Contracts that recognise a delegated account by the exact prefix 0xef0100: what a migrated account (0xef0101) gets.

Real code: Optimism's L1StandardBridge and OptimismPortal, copied from mainnet with what a deposit reads. Both treat a
caller as an account when it is the transaction's origin, or when its code is 23 bytes starting with 0xef0100. The bridge
refuses any other caller. The portal accepts it but credits the deposit, on the other chain, to an aliased address.

    D1, D2   the account calls directly: plain, then migrated (a frame transaction)
    D3, D4   someone else submits and the account's code makes the call: delegated (0xef0100), then migrated (0xef0101)
Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
OPS.update(SUB=0x03, CALLVALUE=0x34, CALL=0xf1, DUP3=0x82)
BRIDGE, PORTAL = "0x99c9fc46f92e8a1c0dec1b1747d010903e884be1", "0xbeb5fc579115071764c7423a4f12edde41f106ed"
V_ = 10**15; dep_bridge = sel("depositETH(uint32,bytes)") + w32(200_000) + w32(64) + w32(0)
dep_portal = lambda to: sel("depositTransaction(address,uint256,uint64,bool,bytes)") + w32(to) + w32(V_) + w32(100_000) + w32(0) + w32(160) + w32(0)
al = {}
for to, data in ((BRIDGE, dep_bridge), (PORTAL, dep_portal(bytes(19) + b"\x01"))):
    for e in main("eth_createAccessList", [{"from": "0x" + "77" * 20, "to": to, "data": hx(data), "value": hex(V_)}, "latest"])["accessList"]:
        al.setdefault(e["address"].lower(), set()).update(e["storageKeys"])
meter = bytes.fromhex(main("eth_getStorageAt", [PORTAL, hx(w32(1)), "latest"])[2:])   # the portal's gas meter stores the block of its last deposit: set it to 0, the test chain is younger
clone([{"address": a, "storageKeys": sorted(s)} for a, s in al.items()], {PORTAL: {hx(w32(1)): bytes(8) + meter[8:]}}); B_, P_ = CLONES[BRIDGE], CLONES[PORTAL]
TOPIC = hx(k(b"TransactionDeposited(address,address,uint256,bytes)")); alias = lambda a: ((int.from_bytes(a, "big") + 0x1111000000000000000000000000000000001111) % 2**160).to_bytes(20, "big")
def credited(rc):   # the address the portal's deposit event names as sender on the other chain
    for l in (rc or {}).get("logs", []) + [l for f in (rc or {}).get("frameReceipts", []) for l in f.get("logs", [])]:
        if l["address"].lower() == hx(P_) and l["topics"][0] == TOPIC: return bytes.fromhex(l["topics"][1][-40:])
def legacy(a, to, value, data, gas_limit=1_500_000):
    body = [nonce(a.addr), int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, gas_limit, to, value, data]; v, r, s = ecsign(a.priv, k(F.rlp(body + [CHAIN, 0, 0]))); return send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))
def framed(a, to, data): return send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, to, 1_200_000, 400_000, data, value=V_)], [(0, pqp)])[0])
who = lambda rc, a: "no deposit" if credited(rc) is None else "the account" if credited(rc) == a.addr else "the aliased address" if credited(rc) == alias(a.addr) else hx(credited(rc))
ok = lambda rc: bool(rc) and (rc["status"] == "0x1" if "frameReceipts" not in rc else statuses(rc) == [1] * 3)

print("\nThe account calls directly")
p = Account("px-plain"); p.fund(); m = Account("px-migrated"); m.fund(); migrate(m)
rc1, e1 = legacy(p, B_, V_, dep_bridge); rc2, e2 = legacy(p, P_, V_, dep_portal(p.addr))
check("D1", "plain account: the bridge accepts the deposit, the portal credits the account", ok(rc1) and ok(rc2) and credited(rc2) == p.addr, e1 or e2 or "portal credits " + who(rc2, p))
rc1, e1 = framed(m, B_, dep_bridge); rc2, e2 = framed(m, P_, dep_portal(m.addr))
check("D2", "migrated account, in a frame transaction: the same. Its code is not looked at, because it is the origin", ok(rc1) and ok(rc2) and credited(rc2) == m.addr, e1 or e2 or "portal credits " + who(rc2, m))

print("\nSomeone else submits, the account's code makes the call")
# a test delegate that forwards any call (to, data) with the value sent, and retires the old key when the account asks
FWD, _ = deploy(asm("""
    CALLDATASIZE ISZERO @stop JUMPI
    0x00 CALLDATALOAD ISZERO @retire JUMPI
    0x20 CALLDATASIZE SUB DUP1 0x20 0x00 CALLDATACOPY
    0x00 0x00 DUP3 0x00 CALLVALUE 0x00 CALLDATALOAD GAS CALL ISZERO @fail JUMPI STOP
  retire: CALLER ADDRESS EQ ISZERO @fail JUMPI 0x20 CALLDATALOAD SETSELFDELEGATE
  stop: STOP
  fail: 0x00 0x00 REVERT"""))
a = Account("px-relayed"); a.fund(); n = nonce(a.addr); v, r, s = ecsign(a.priv, k(b"\x05" + F.rlp([CHAIN, FWD, n + 1])))
body = [CHAIN, n, 10**9, int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 200_000, a.addr, 0, b"", [], [[CHAIN, FWD, n + 1, v, r, s]]]
v2, r2, s2 = ecsign(a.priv, k(b"\x04" + F.rlp(body))); rc, err = send(b"\x04" + F.rlp(body + [v2, r2, s2])); assert rc and code(a.hex) == "0xef0100" + FWD.hex(), err
relay = lambda to, data: pay(a.addr, V_, w32(to) + data, 1_500_000)
def reason(to, data):
    try: rpc("eth_call", [{"from": "0x" + "99" * 20, "to": a.hex, "data": hx(w32(to) + data)}, "latest"]); return "accepted"
    except RuntimeError as e: return str(e)
rc1 = relay(B_, dep_bridge); rc2 = relay(P_, dep_portal(a.addr))
check("D3", "delegated account (0xef0100): the bridge accepts, the portal credits the account", ok(rc1) and ok(rc2) and credited(rc2) == a.addr, "portal credits " + who(rc2, a))
rc, err = legacy(a, a.addr, 0, w32(0) + w32(FWD), 200_000); assert rc and code(a.hex) == "0xef0101" + FWD.hex(), (err, code(a.hex))
rc1 = relay(B_, dep_bridge); rc2 = relay(P_, dep_portal(a.addr))
check("D4", "the same account after migrating (0xef0101): the bridge refuses the deposit", rc1["status"] == "0x0", "bridge status %s" % rc1["status"])
check("D5", "and the portal accepts it but credits another address: the account's alias", ok(rc2) and credited(rc2) == alias(a.addr), "portal credits " + who(rc2, a))
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok_, "detail": dd} for i, w, ok_, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-prefix-%d.json" % CHAIN), "w"), indent=1)
