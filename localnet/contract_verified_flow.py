"""Migration with no frame transaction and a proved key (X6), and isValidSignature after it (M5).

    V       the Solidity leanSPHINCS verifier of ethereum/lean-sphincs (evm/src/LeanSphincs.sol), compiled with Foundry:
            cd localnet/.cache/lean-sphincs/evm && forge build --skip test
    D       the test delegate of lib.py plus two functions that check a signature by calling V:
            migrate(delegate, pk, sig)        sig signs keccak256(chainid, account): store keccak256(pk), then SETSELFDELEGATE
            isValidSignature(bytes32, bytes)  ERC-1271, the bytes being pk || sig
Run after starting a chain (see README.md)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib import *
import pq
OPS.update(AND=0x16, SHL=0x1b, KECCAK256=0x20, CALLDATACOPY=0x37, CHAINID=0x46, MLOAD=0x51, MSTORE=0x52, GAS=0x5a, STATICCALL=0xfa)
PK, _ = pq.key(); KEY = F.keccak(PK); pqp = lambda d: PK + pq.sign(d)
ART = os.path.join(os.environ.get("LEAN_SPHINCS", os.path.join(HERE, ".cache", "lean-sphincs")), "evm", "out", "LeanSphincs.sol", "LeanSphincs.json")
if not os.path.exists(ART): sys.exit("compile the verifier first: cd localnet/.cache/lean-sphincs/evm && forge build --skip test")
art = json.load(open(ART)); INIT = bytes.fromhex(art["bytecode"]["object"][2:]); RUNTIME = art["deployedBytecode"]["object"]
rc = pay(None, 0, INIT, 25_000_000)
assert rc["status"] == "0x1" and code(rc["contractAddress"]) == RUNTIME, ("verifier not deployed", rc["status"])
V = bytes.fromhex(rc["contractAddress"][2:]); print("   verifier: %d bytes, deployed for %d gas" % (len(RUNTIME) // 2 - 1, int(rc["gasUsed"], 16)))
SEL_MIGRATE, SEL_1271 = F.keccak(b"migrate(address,bytes,bytes)")[:4], bytes.fromhex("1626ba7e")
def call_v(pk_at, sig_at):   # with m0 on the stack: build verify(P, root, m0, 0, sig) in memory, call V, leave "accepted" on the stack
    return f"""0xf2fd7e98 0xe0 SHL 0x00 MSTORE
    0x{pk_at:02x} CALLDATALOAD 0x70 SHR 0x70 SHL 0x04 MSTORE          ; P: the first 18 bytes of pk
    0x{pk_at + 18:02x} CALLDATALOAD 0x70 SHR 0x70 SHL 0x24 MSTORE     ; root: the last 18
    0x44 MSTORE 0x00 0x64 MSTORE 0xa0 0x84 MSTORE 0x160e 0xa4 MSTORE  ; m0, m1 = 0, offset, length 5646
    0x160e 0x{sig_at:02x} 0xc4 CALLDATACOPY
    0x20 0x00 0x16e4 0x00 0x{V.hex()} GAS STATICCALL
    0x00 MLOAD 0x01 EQ AND"""
SRC = DELEGATE_SRC.replace("CALLER ADDRESS EQ ISZERO @fail JUMPI      ; functions only from the account itself (SENDER frames)\n    0x00 CALLDATALOAD 0xe0 SHR",
    "0x00 CALLDATALOAD 0xe0 SHR\n    DUP1 0x1626ba7e EQ @isvalid JUMPI\n    CALLER ADDRESS EQ ISZERO @fail JUMPI").replace("@fail JUMP\n", f"DUP1 0x{SEL_MIGRATE.hex()} EQ @migrate JUMPI\n    @fail JUMP\n", 1) + f"""
  migrate:                                    ; selector | delegate (32) | pk (36) | sig (5646)
    POP 0x00 SLOAD ISZERO ISZERO @fail JUMPI
    CHAINID 0x00 MSTORE ADDRESS 0x20 MSTORE 0x40 0x00 KECCAK256
    {call_v(0x24, 0x48)} ISZERO @fail JUMPI
    0x24 0x24 0x00 CALLDATACOPY 0x24 0x00 KECCAK256 0x00 SSTORE
    0x04 CALLDATALOAD SETSELFDELEGATE
  isvalid:                                    ; selector | hash | 0x40 | 5682 | pk (36) | sig (5646)
    POP 0x24 0x64 0x00 CALLDATACOPY 0x24 0x00 KECCAK256 0x00 SLOAD EQ ISZERO @fail JUMPI
    0x04 CALLDATALOAD
    {call_v(0x64, 0x88)} ISZERO @fail JUMPI
    0x1626ba7e 0xe0 SHL 0x00 MSTORE 0x20 0x00 RETURN
"""
assert SRC.count("@isvalid") == 1 and SRC.count("@migrate") == 1
D, _ = deploy(asm(SRC)); print("   delegate: %d bytes" % len(asm(SRC)))
w32 = lambda x: (x if isinstance(x, bytes) else x.to_bytes(32, "big")).rjust(32, b"\0")
def type4(a, data, gas_limit=2_000_000):
    n = nonce(a.addr); v, r, s = ecsign(a.priv, F.keccak(b"\x05" + F.rlp([CHAIN, D, n + 1])))
    body = [CHAIN, n, 10**9, int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, gas_limit, a.addr, 0, data, [], [[CHAIN, D, n + 1, v, r, s]]]
    v2, r2, s2 = ecsign(a.priv, F.keccak(b"\x04" + F.rlp(body))); return send(b"\x04" + F.rlp(body + [v2, r2, s2]))
def slot0(a): return rpc("eth_getStorageAt", [a.hex, "0x0", "latest"])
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
