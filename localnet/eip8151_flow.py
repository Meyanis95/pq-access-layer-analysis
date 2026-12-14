"""EIP-8151 as an app meets it: a contract that checks a signature with ecrecover, before and after the signer migrates.

    V       a "permit-like" verifier: accepts if ecrecover(hash, v, r, s) == signer, with a caller-chosen gas for the call
    D       the test delegate of lib.py, plus vouchAndCall: vouch for one signature, call V, clear the vouch
Ids E1 to E8 are recorded in runs/. Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib, pq
OPS.update(ADD=0x01, KECCAK256=0x20, CALLDATACOPY=0x37, MLOAD=0x51, MSTORE=0x52, GAS=0x5a, TSTORE=0x5d, SWAP1=0x90, CALL=0xf1, STATICCALL=0xfa)
PK, _ = pq.key(); KEY = F.keccak(PK); pqp = lambda d: PK + pq.sign(d)
VOUCH_PREFIX = F.keccak(b"EIP-8151 vouch")
assert VOUCH_PREFIX.hex() == "0a49df071b52ad385cf3b868cfb9a22dcb15cf05316eb181a1c94a3b7ef68e19"
# V: calldata = signer(32) | hash | v | r | s | gas for the ecrecover call (32 each)
V_SRC = """
    0x80 0x20 0x00 CALLDATACOPY                 ; hash, v, r, s -> memory 0..128
    0x00 0x80 MSTORE
    0x20 0x80 0x80 0x00 0x01 0xa0 CALLDATALOAD STATICCALL POP    ; ecrecover, result at memory 128
    0x80 MLOAD 0x00 CALLDATALOAD EQ @ok JUMPI
    0x00 0x00 REVERT                            ; "invalid signature"
  ok:
    0x00 SLOAD 0x01 ADD 0x00 SSTORE             ; count accepted signatures
    0x01 0x00 MSTORE 0x20 0x00 RETURN
"""
SEL_VOUCH = F.keccak(b"vouchAndCall(address,bytes32,uint256,uint256,uint256)")[:4]
D_SRC = DELEGATE_SRC.replace(f"DUP1 0x{SEL_RETIRE.hex()} EQ @retire JUMPI", f"DUP1 0x{SEL_RETIRE.hex()} EQ @retire JUMPI\n    DUP1 0x{SEL_VOUCH.hex()} EQ @vouch JUMPI") + f"""
  vouch:                                        ; only reachable from the account itself, after validation
    POP
    0x{VOUCH_PREFIX.hex()} 0x00 MSTORE
    0x80 0x24 0x20 CALLDATACOPY                 ; hash, v, r, s after the prefix
    0xa0 0x00 KECCAK256                         ; the vouch slot
    DUP1 0x01 SWAP1 TSTORE                      ; vouch
    ADDRESS 0x0100 MSTORE  0x80 0x24 0x0120 CALLDATACOPY  0xffffff 0x01a0 MSTORE
    0x20 0x00 0xc0 0x0100 0x00 0x04 CALLDATALOAD GAS CALL
    SWAP1 0x00 SWAP1 TSTORE                     ; clear the vouch
    ISZERO @fail JUMPI STOP
"""
V, _ = deploy(asm(V_SRC)); D, _ = deploy(asm(D_SRC))
ALL = 0xffffff
def vdata(acct, digest, gas_for_ecrecover):
    v, r, s = ecsign(acct.priv, digest)
    return acct.addr.rjust(32, b"\x00") + digest + (27 + v).to_bytes(32, "big") + r.to_bytes(32, "big") + s.to_bytes(32, "big") + gas_for_ecrecover.to_bytes(32, "big")
def accepts(acct, digest, g=ALL):
    try: return rpc("eth_call", [{"to": hx(V), "data": hx(vdata(acct, digest, g))}, "latest"]).endswith("01")
    except RuntimeError: return False
def counter(): return int(rpc("eth_getStorageAt", [hx(V), "0x0", "latest"]), 16)
M = F.keccak(b"a permit the user signed")

print("verifier", hx(V), "| delegate", hx(D))
p = Account("e-plain"); p.fund()
check("E1", "plain account: the contract accepts its signature", accepts(p, M))
check("E2", "plain account, contract forwards a fixed 3,000 gas to ecrecover: rejected", not accepts(p, M, 3000))
check("E2b", "same with 6,099 gas: rejected; with 6,100: accepted", not accepts(p, M, 6099) and accepts(p, M, 6100), "6099->%s 6100->%s" % (accepts(p, M, 6099), accepts(p, M, 6100)))
d = Account("e-7702"); d.fund(); n = nonce(d.addr)
v, r, s = ecsign(d.priv, F.keccak(b"\x05" + F.rlp([CHAIN, D, n + 1])))
body = [CHAIN, n, 10**9, int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 500_000, d.addr, 0, b"", [], [[CHAIN, D, n + 1, v, r, s]]]
v2, r2, s2 = ecsign(d.priv, F.keccak(b"\x04" + F.rlp(body))); rc, err = send(b"\x04" + F.rlp(body + [v2, r2, s2]))
check("E3", "EIP-7702 delegated account (0xef0100): the contract still accepts its signature", code(d.hex).startswith("0xef0100") and accepts(d, M), err or code(d.hex)[:10])
m = Account("e-migrated"); m.fund()
check("E4a", "account before migration: accepted", accepts(m, M))
rc, err = send(frame_tx(m, [secp_frame(m), pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, F.ATOMIC_BATCH_FLAG, None, 40_000, 250_000, F.SET_DELEGATE_SELECTOR + D), F.frame(F.SENDER, 0, None, 80_000, 120_000, SEL_SETKEY + KEY)], [(0, m.secp_proof), (1, pqp)])[0])
check("E4", "after migration: the same signature is rejected by the contract", rc and code(m.hex) == "0xef0101" + D.hex() and not accepts(m, M), err or code(m.hex)[:10])
before = counter(); vv, rr, ss = ecsign(m.priv, M)
call = SEL_VOUCH + V.rjust(32, b"\x00") + M + (27 + vv).to_bytes(32, "big") + rr.to_bytes(32, "big") + ss.to_bytes(32, "big")
rc, err = send(frame_tx(m, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, None, 150_000, 250_000, call)], [(0, pqp)])[0])
check("E5", "migrated account vouches for that signature inside its own transaction: accepted", rc and statuses(rc) == [1, 1, 1] and counter() == before + 1, (err or str(statuses(rc))) + " counter %d->%d" % (before, counter()))
if rc: print("   gas of the vouching transaction:", int(rc["gasUsed"], 16), gas(rc))
check("E6", "once that transaction is over, the same signature is rejected again", not accepts(m, M))
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "results-8151-%d.json" % CHAIN), "w"), indent=1)
