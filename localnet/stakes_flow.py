"""What a user holds through a signature of the old key, before and after migrating. Real mainnet code, our own keys.

    G   a Safe 1.4.1 (proxy and singleton copied from mainnet) with the user as its only owner, holding 1 ETH
    W   a BitGo-style 2-of-3 wallet with fixed signers (0x097511b9... copied from mainnet), holding 1 ETH
    P   a UNI permit signed before migration and submitted after
Run after starting a chain (see README.md). Choose one with ONLY=G, W or P."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
ETH = 10**18; only = os.environ.get("ONLY", "GWP"); sink = Account("st-sink"); sink.fund(0.01)
bal = lambda a: int(rpc("eth_getBalance", [a if isinstance(a, str) else hx(a), "latest"]), 16)
def as_account(a, target, data):   # a migrated account acts: one frame transaction signed by the new key
    return send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, target, 300_000, 250_000, data)], [(0, pqp)])[0])
def relay(c, data): rc = pay(c, 0, data, 1_000_000); return rc["status"] == "0x1"
def would(frm, c, data):
    try: rpc("eth_call", [{"from": frm, "to": hx(c), "data": hx(data)}, "latest"]); return True
    except RuntimeError: return False

if "G" in only:
    print("\nSafe 1.4.1, one owner"); PROXY, SINGLETON = "0xc06145782f31030db1c40b203be6b0fd53410b6d", "0x41675c099f32341bf84bfc5382af534df5c7461a"
    o = Account("st-safe-owner"); o.fund(); one = w32(1); m = lambda key, slot: hx(k(w32(key) + w32(slot)))
    clone([{"address": SINGLETON, "storageKeys": []}, {"address": PROXY, "storageKeys": [hx(w32(0))]}],
          {PROXY: {m(one, 2): w32(o.addr), m(o.addr, 2): one, hx(w32(3)): one, hx(w32(4)): one, hx(w32(5)): w32(0)}})
    S = CLONES[PROXY]; assert pay(S, ETH)["status"] == "0x1"
    args = lambda value, tail: w32(sink.addr) + w32(value) + w32(320) + w32(0) * 6 + tail
    def safe_hash(value):
        n = int(rpc("eth_call", [{"to": hx(S), "data": hx(sel("nonce()"))}, "latest"]), 16)
        return bytes.fromhex(rpc("eth_call", [{"to": hx(S), "data": hx(sel("getTransactionHash(address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,uint256)") + args(value, w32(n)) + w32(0))}, "latest"])[2:])
    execd = lambda value, sig: sel("execTransaction(address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,bytes)") + args(value, w32(352)) + w32(0) + w32(len(sig)) + sig + bytes(-len(sig) % 32)
    before = bal(S); ok = relay(S, execd(ETH // 10, sig65(o, safe_hash(ETH // 10))))
    check("G1", "before: the owner signs with its key, anyone submits: the Safe pays", ok and bal(S) == before - ETH // 10)
    migrate(o); before = bal(S); ok = relay(S, execd(ETH // 10, sig65(o, safe_hash(ETH // 10))))
    check("G2", "owner migrated, same kind of signature: the Safe refuses", not ok and bal(S) == before)
    rc, err = as_account(o, S, execd(ETH // 10, w32(o.addr) + w32(0) + b"\x01"))
    check("G3", "owner migrated, calls the Safe itself with its new key: the Safe pays", rc and statuses(rc) == [1] * 3 and bal(S) == before - ETH // 10, err or "gas %d" % int(rc["gasUsed"], 16))
    h = safe_hash(ETH // 10); blob = PK + pq.sign(h); csig = w32(o.addr) + w32(65) + b"\x00" + w32(len(blob)) + blob
    print("G4   info a contract signature of the new key, submitted by anyone (Safe 1.4.1 asks the owner with the older isValidSignature(bytes,bytes)):", "accepted" if would("0x" + "11" * 20, S, execd(ETH // 10, csig)) else "refused with this test delegate, which answers only isValidSignature(bytes32,bytes)")

if "W" in only:
    print("\nBitGo-style wallet, 2 of 3 fixed signers"); WALLET = "0x097511b9af934c6acb44ba110c24783f57fb4cbb"
    A, B, C = (Account("st-w-" + x) for x in "abc"); [x.fund() for x in (A, B, C)]; base = int.from_bytes(k(w32(0)), "big")
    clone([{"address": WALLET, "storageKeys": []}], {WALLET: {hx(w32(0)): w32(3), **{hx(w32(base + i)): w32(x.addr) for i, x in enumerate((A, B, C))}}})
    W = CLONES[WALLET]; assert pay(W, ETH)["status"] == "0x1" and bal(W) == ETH, "the wallet did not take the deposit"
    seq = [0]; expire = int(time.time()) + 10**6
    def send_multisig(cosigner, value, prefixed):
        seq[0] += 1; h = k(b"ETHER" + sink.addr + w32(value) + w32(expire) + w32(seq[0]))
        if prefixed: h = k(b"\x19Ethereum Signed Message:\n32" + h)
        return sel("sendMultiSig(address,uint256,bytes,uint256,uint256,bytes)") + w32(sink.addr) + w32(value) + w32(192) + w32(expire) + w32(seq[0]) + w32(224) + w32(0) + w32(65) + sig65(cosigner, h) + bytes(31)
    prefixed = would(A.hex, W, send_multisig(B, 1, True)); assert prefixed or would(A.hex, W, send_multisig(B, 1, False)), "could not drive sendMultiSig"
    def by_plain(sender, cosigner, value=ETH // 10):
        data = send_multisig(cosigner, value, prefixed); body = [nonce(sender.addr), int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 300_000, W, 0, data]
        v, r, s = ecsign(sender.priv, k(F.rlp(body + [CHAIN, 0, 0]))); rc, err = send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s])); return rc and rc["status"] == "0x1"
    before = bal(W); ok = by_plain(A, B); check("W1", "before: signer A sends, co-signed by B: the wallet pays", ok and bal(W) == before - ETH // 10)
    migrate(B); before = bal(W); ok = by_plain(A, B); check("W2", "B migrated; A sends, co-signed by B: refused", not ok and bal(W) == before)
    rc, err = as_account(B, W, send_multisig(C, ETH // 10, prefixed))
    check("W3", "B migrated; B sends with its new key, co-signed by C (not migrated): the wallet pays", rc and statuses(rc) == [1] * 3 and bal(W) == before - ETH // 10, err or "gas %d" % int(rc["gasUsed"], 16))
    migrate(C); ok = by_plain(A, C) or by_plain(A, B); check("W4", "B and C migrated; A sends, co-signed by either: refused", not ok)
    check("W5", "B and C migrated; B or C sends, co-signed by A (the last plain signer): still possible", would(B.hex, W, send_multisig(A, 1, prefixed)) and would(C.hex, W, send_multisig(A, 1, prefixed)))
    migrate(A); before = bal(W); pairs = [(s, c) for s in (A, B, C) for c in (A, B, C) if s is not c]
    check("W6", "all three migrated: none of the six sender and co-signer pairs can move the funds. They are locked", not any(would(s.hex, W, send_multisig(c, 1, prefixed)) for s, c in pairs) and bal(W) == before, "%.1f ETH left in the wallet" % (bal(W) / ETH))

if "P" in only:
    print("\nUNI permit signed before migration"); UNI = "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984"; u = Account("st-permit"); u.fund(); SP = bytes.fromhex("22" * 20)
    PT = k(b"Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)"); DT = k(b"EIP712Domain(string name,uint256 chainId,address verifyingContract)")
    dig = lambda chain, c: k(b"\x19\x01" + k(DT + k(b"Uniswap") + w32(chain) + w32(c)) + k(PT + w32(u.addr) + w32(SP) + w32(7) + w32(0) + w32(2**40)))
    call = lambda d: sel("permit(address,address,uint256,uint256,uint8,bytes32,bytes32)") + w32(u.addr) + w32(SP) + w32(7) + w32(2**40) + (lambda v, r, s: w32(27 + v) + w32(r) + w32(s))(*ecsign(u.priv, d))
    clone(main("eth_createAccessList", [{"from": "0x" + "11" * 20, "to": UNI, "data": hx(call(dig(1, bytes.fromhex(UNI[2:]))))}, "latest"])["accessList"]); T = CLONES[UNI]
    signed = call(dig(CHAIN, T)); check("P1", "the permit is valid when signed (simulated, not submitted)", would("0x" + "11" * 20, T, signed))
    migrate(u); ok = relay(T, signed)
    allowance = int(rpc("eth_call", [{"to": hx(T), "data": hx(sel("allowance(address,address)") + w32(u.addr) + w32(SP))}, "latest"]), 16)
    check("P2", "submitted after the signer migrated: refused, no allowance given", not ok and allowance == 0)
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-stakes-%d.json" % CHAIN), "w"), indent=1)
