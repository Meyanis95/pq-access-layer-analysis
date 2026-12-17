"""What a user holds through a signature of the old key, before and after migrating. Real mainnet code, our own keys.

    G   a Safe 1.4.1 (proxy and singleton copied from mainnet) with the user as its only owner, holding 1 ETH
    W   a BitGo-style 2-of-3 wallet with fixed signers (0x097511b9... copied from mainnet), holding 1 ETH
    O   an Ownbit 2-of-3 wallet with fixed owners (0xb7edb5d7... copied from mainnet), holding 1 ETH: every approval is a signature
    H   WETH (copied from mainnet): unwrapping pays the account with `transfer`, which gives its code 2,300 gas
    N   FoMo3D Long (copied from mainnet, with our account in the place of a real player): withdraw refuses a caller with code
    Y   CoordinationPaymentChannels (copied from mainnet): a staked amount leaves only with the keeper's own signature
    T   an ERC-721 (Pudgy Penguins) and an ERC-1155 (Parallel Alpha), copied from mainnet: receiving a token calls the account's code
    P   a UNI permit signed before migration and submitted after
Run after starting a chain (see README.md). Choose with ONLY=G, W, O, H, N, Y, T or P."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
ETH = 10**18; only = os.environ.get("ONLY", "GWOHNYTP"); sink = Account("st-sink"); sink.fund(0.01)
bal = lambda a: int(rpc("eth_getBalance", [a if isinstance(a, str) else hx(a), "latest"]), 16)
def as_account(a, target, data):   # a migrated account acts: one frame transaction signed by the new key
    return send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, target, 300_000, 250_000, data)], [(0, pqp)])[0])
def legacy_tx(a, to, value, data, gas_limit=300_000):   # an ordinary transaction signed by the account's ECDSA key
    body = [nonce(a.addr), int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, gas_limit, to, value, data]; v, r, s = ecsign(a.priv, k(F.rlp(body + [CHAIN, 0, 0]))); return send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))
def reverts(frm, c, data):
    try: rpc("eth_call", [{"from": frm, "to": hx(c), "data": hx(data)}, "latest"]); return ""
    except RuntimeError as e: return str(e)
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
    # two owners, both migrated: neither can sign, so one approves the hash on chain and the other executes
    o1, o2 = sorted((Account("st-safe-o1"), Account("st-safe-o2")), key=lambda x: x.addr); o1.fund(); o2.fund(); two = w32(2); del CLONES[PROXY]
    clone([{"address": PROXY, "storageKeys": [hx(w32(0))]}], {PROXY: {m(one, 2): w32(o1.addr), m(o1.addr, 2): w32(o2.addr), m(o2.addr, 2): one, hx(w32(3)): two, hx(w32(4)): two, hx(w32(5)): w32(0)}})
    S = CLONES[PROXY]; assert pay(S, ETH)["status"] == "0x1"; migrate(o1); migrate(o2); h = safe_hash(ETH // 10); both = b"".join(w32(x.addr) + w32(0) + b"\x01" for x in (o1, o2))
    check("G5", "two owners, both migrated; before any approval the Safe refuses the second owner", not would(o2.hex, S, execd(ETH // 10, both)))
    rc1, err1 = as_account(o1, S, sel("approveHash(bytes32)") + h); before = bal(S); rc, err = as_account(o2, S, execd(ETH // 10, both))
    check("G6", "the first owner approves the hash on chain, the second executes, each with its new key: the Safe pays", rc1 and rc and statuses(rc1) == [1] * 3 and statuses(rc) == [1] * 3 and bal(S) == before - ETH // 10, err1 or err or "gas %d + %d" % (int(rc1["gasUsed"], 16), int(rc["gasUsed"], 16)))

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

if "O" in only:
    print("\nOwnbit wallet, 2 of 3 fixed owners, every approval a signature"); OWNBIT = "0xb7edb5d79c1cde621f0ad0bdd01cfe85e017d60f"
    A, B, C = (Account("st-o-" + x) for x in "abc"); [x.fund() for x in (A, B, C)]; base = int.from_bytes(k(w32(1)), "big")   # slots: 0 isOwner, 1 owners, 2 required, 3 spendNonce
    clone([{"address": OWNBIT, "storageKeys": []}], {OWNBIT: {hx(w32(1)): w32(3), hx(w32(2)): w32(2), **{hx(w32(base + i)): w32(x.addr) for i, x in enumerate((A, B, C))}, **{hx(k(w32(x.addr) + w32(0))): w32(1) for x in (A, B, C)}}})
    O = CLONES[OWNBIT]; assert pay(O, ETH)["status"] == "0x1" and bal(O) == ETH, "the wallet did not take the deposit"
    def spend(signers, value=ETH // 10):
        n = int(rpc("eth_call", [{"to": hx(O), "data": hx(sel("getSpendNonce()"))}, "latest"]), 16)
        h = k(b"\x19Ethereum Signed Message:\n32" + k(O + sink.addr + w32(value) + w32(n))); sigs = [ecsign(x.priv, h) for x in signers]; arr = lambda xs: w32(len(xs)) + b"".join(w32(x) for x in xs); q = 32 * (len(sigs) + 1)
        return sel("spend(address,uint256,uint8[],bytes32[],bytes32[],bytes)") + w32(sink.addr) + w32(value) + w32(192) + w32(192 + q) + w32(192 + 2 * q) + w32(192 + 3 * q) + arr([v for v, r, s in sigs]) + arr([r for v, r, s in sigs]) + arr([s for v, r, s in sigs]) + w32(0)
    before = bal(O); ok = relay(O, spend([A, B])); check("O1", "before: owners A and B sign, anyone submits: the wallet pays", ok and bal(O) == before - ETH // 10)
    migrate(A); before = bal(O); ok = relay(O, spend([A, B])); check("O2", "A migrated; signed by A and B: refused", not ok and bal(O) == before)
    ok = relay(O, spend([B, C])); check("O3", "A migrated; signed by B and C (both plain): the wallet pays", ok and bal(O) == before - ETH // 10)
    migrate(B); before = bal(O); sets = [[A, B], [A, C], [B, C], [A, B, C]]
    check("O4", "A and B migrated, C plain: no set of signatures is accepted, from any sender. The funds are locked with one owner still plain", not any(would(f, O, spend(x)) for x in sets for f in (A.hex, B.hex, C.hex, "0x" + "11" * 20)) and bal(O) == before, "%.1f ETH left in the wallet" % (bal(O) / ETH))

if "H" in only:
    print("\nWETH: unwrapping pays the account with 2,300 gas"); WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"; u1, u2 = Account("st-weth-1"), Account("st-weth-2"); u1.fund(); u2.fund(); half = ETH // 100
    clone([{"address": WETH, "storageKeys": []}], {WETH: {hx(k(w32(x.addr) + w32(3))): w32(half) for x in (u1, u2)}}); T = CLONES[WETH]; assert pay(T, 2 * half)["status"] == "0x1"
    weth = lambda a: int(rpc("eth_call", [{"to": hx(T), "data": hx(sel("balanceOf(address)") + w32(a))}, "latest"]), 16)
    migrate(u1); rc, err = as_account(u1, T, sel("withdraw(uint256)") + w32(half))
    check("H1", "migrated account whose code does nothing on a plain payment: it unwraps its WETH", rc and statuses(rc) == [1] * 3 and weth(u1.addr) == 0, err or "gas %d" % int(rc["gasUsed"], 16))
    D2, _ = deploy(asm(SRC.replace("stop: STOP", "stop: 0x01 0x01 SSTORE STOP")))   # the same delegate, but it writes one storage slot when paid
    rc, err = type4(u2, SEL_MIGRATE + w32(D2) + PK + pq.sign(k(w32(CHAIN) + w32(u2.addr)))); assert rc and rc["status"] == "0x1" and code(u2.hex) == "0xef0101" + D2.hex(), err
    rc, err = as_account(u2, T, sel("withdraw(uint256)") + w32(half))
    check("H2", "migrated account whose code writes storage when paid: unwrapping fails, the WETH stays wrapped", rc and statuses(rc) == [1, 1, 0] and weth(u2.addr) == half, err or "frames %s" % statuses(rc))
    rc, err = as_account(u2, T, sel("transfer(address,uint256)") + w32(sink.addr) + w32(half))
    check("H3", "the same account can still send the WETH away as a token", rc and statuses(rc) == [1] * 3 and weth(sink.addr) == half, err or "gas %d" % int(rc["gasUsed"], 16))

if "N" in only:
    print("\nFoMo3D Long: only an account without code may withdraw"); FOMO, PLAYER = "0xa62142888aba8370742be823c1782d17a0389da1", "0x788c77f0dc39f1688ddf0b2731be0f0fc0a8ef56"
    u1, u2 = Account("st-fomo-plain"), Account("st-fomo-migrated"); u1.fund(); u2.fund(); wd = sel("withdraw()")
    al = main("eth_createAccessList", [{"from": PLAYER, "to": FOMO, "data": hx(wd)}, "latest"])["accessList"]
    slots = become(al, addr(PLAYER), u2.addr)   # both accounts stand in the place of one real player; the winnings are paid to the first
    for a, d in become(al, addr(PLAYER), u1.addr).items(): slots.setdefault(a, {}).update(d)
    clone(al, slots, {FOMO: 14 * ETH}); G_ = CLONES[FOMO]; migrate(u2)
    def legacy(a, to, value, data, gas_limit):
        body = [nonce(a.addr), int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, gas_limit, to, value, data]; v, r, s = ecsign(a.priv, k(F.rlp(body + [CHAIN, 0, 0]))); return send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))
    try: rpc("eth_call", [{"from": u2.hex, "to": hx(G_), "data": hx(wd)}, "latest"]); r = "paid"
    except RuntimeError as e: r = str(e)
    check("N1", "migrated account: withdraw refuses it, because it has code (simulated)", "humans only" in r, r)
    rc, err = as_account(u2, G_, wd); check("N2", "migrated account: the same call in a frame transaction signed by the new key fails", rc and statuses(rc) == [1, 1, 0], err or "frames %s" % statuses(rc))
    before = bal(u1.addr); rc, err = legacy(u1, G_, 0, wd, 600_000); got = (bal(u1.addr) - before) / ETH
    check("N3", "plain account in the same place: withdraw pays the winnings", rc and rc["status"] == "0x1" and got > 1, err or "%.2f ETH received" % got)
    legacy(u1, funder().addr if not DEV else bytes.fromhex(DEV[2:]), bal(u1.addr) - ETH // 100, b"", 21_000)   # give the test ETH back

if "Y" in only:
    print("\nCoordinationPaymentChannels: a stake that leaves only with the keeper's own signature"); CPC, WETH9 = "0x2f06f0df5433fd9ed67845ef6bcc1f50be4117a6", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
    k1, k2, coord = Account("st-keeper-plain"), Account("st-keeper-migrated"), Account("st-coordinator"); k1.fund(); k2.fund(); amt = ETH // 100
    clone([{"address": WETH9, "storageKeys": []}, {"address": CPC, "storageKeys": []}], {CPC: {hx(w32(2)): w32(coord.addr)}}); C_, T_ = CLONES[CPC], CLONES[WETH9]   # slot 2: the coordinator, here our key
    num = lambda c, fn, a: int(rpc("eth_call", [{"to": hx(c), "data": hx(sel(fn) + w32(a))}, "latest"]), 16)
    for x in (k1, k2):   # each keeper wraps ETH and stakes it, as a plain account
        rs = [legacy_tx(x, T_, amt, b"", 400_000), legacy_tx(x, T_, 0, sel("approve(address,uint256)") + w32(C_) + w32(amt), 400_000), legacy_tx(x, C_, 0, sel("stake(uint256)") + w32(amt), 800_000)]; assert all(r and r["status"] == "0x1" for r, e in rs), [(r or {}).get("status", e) for r, e in rs]
    assert num(C_, "stakedAmount(address)", k1.addr) == amt == num(C_, "stakedAmount(address)", k2.addr), "the stake was not taken"
    def commitment(kp):   # the keeper and the coordinator sign the channel's last state, marked for instant withdrawal
        data = b"INSTANT".ljust(32, b"\0"); eh = k(b"\x19Ethereum Signed Message:\n32" + k(w32(kp.addr) + w32(0) + w32(1) + w32(0) + w32(160) + w32(7) + data))
        return w32(32) + w32(kp.addr) + w32(0) + w32(1) + w32(0) + w32(224) + w32(288) + w32(416) + w32(7) + data + w32(65) + sig65(kp, eh) + bytes(31) + w32(65) + sig65(coord, eh) + bytes(31)
    T7 = "((address,uint256,uint256,uint256,bytes,bytes,bytes))"; instant = lambda kp: sel("executeInstantWithdrawal" + T7) + commitment(kp); timelocked = lambda kp: sel("initiateTimelockedWithdrawal" + T7) + commitment(kp)
    rc, err = legacy_tx(k1, C_, 0, instant(k1)); check("Y1", "plain keeper: withdraws its stake with its own signature and the coordinator's", rc and rc["status"] == "0x1" and num(T_, "balanceOf(address)", k1.addr) == amt and num(C_, "stakedAmount(address)", k1.addr) == 0, err or "")
    migrate(k2); rc, err = as_account(k2, C_, instant(k2))
    check("Y2", "migrated keeper, same call in a frame transaction: refused, the stake stays in the contract", rc and statuses(rc) == [1, 1, 0] and num(C_, "stakedAmount(address)", k2.addr) == amt, err or reverts(k2.hex, C_, instant(k2)))
    r1, r2 = reverts(k2.hex, C_, timelocked(k2)), reverts(coord.hex, C_, timelocked(k2))
    check("Y3", "the other exit, a timelocked withdrawal, is refused too, started by the keeper or by the coordinator", bool(r1) and bool(r2), "keeper: %s | coordinator: %s" % (r1[-45:], r2[-52:]))

if "T" in only:
    print("\nERC-721 and ERC-1155: receiving calls the account's code"); NFT, MULTI = "0xbd3531da5cf5857e7cfaa92426877b022e612cf8", "0x76be3b62873462d2142405439777e971754e8e77"
    TOKEN = int(os.environ.get("NFT_ID", "100")); HOLDER, ID = "0x60de9f1e06789eb1a4713e55f85c5f9a918f5aaa", 0x27e5   # a plain account that holds this ERC-1155 id on mainnet
    owner = "0x" + main("eth_call", [{"to": NFT, "data": hx(sel("ownerOf(uint256)") + w32(TOKEN))}, "latest"])[-40:]; held = int(main("eth_call", [{"to": NFT, "data": hx(sel("balanceOf(address)") + w32(addr(owner)))}, "latest"]), 16)
    assert int(main("eth_call", [{"to": MULTI, "data": hx(sel("balanceOf(address,uint256)") + w32(addr(HOLDER)) + w32(ID))}, "latest"]), 16) > 0 and held < 200, "the mainnet holder moved on: set another one"
    # the delegate of verified.py, plus the three receiver functions: each returns its own selector
    HOOKS = SRC.replace("DUP1 0x1626ba7e EQ @isvalid JUMPI", "DUP1 0x1626ba7e EQ @isvalid JUMPI\n    DUP1 0x150b7a02 EQ @hook JUMPI DUP1 0xf23a6e61 EQ @hook JUMPI DUP1 0xbc197c81 EQ @hook JUMPI") + "  hook: 0xe0 SHL 0x00 MSTORE 0x20 0x00 RETURN\n"
    assert HOOKS.count("@hook") == 3; DH, _ = deploy(asm(HOOKS))
    o = Account("st-token-owner"); o.fund(); m1, m2 = Account("st-token-m1"), Account("st-token-m2"); m1.fund(); m2.fund(); migrate(m1)
    rc, err = type4(m2, SEL_MIGRATE + w32(DH) + PK + pq.sign(k(w32(CHAIN) + w32(m2.addr)))); assert rc and code(m2.hex) == "0xef0101" + DH.hex(), err
    safe721 = lambda f, t: sel("safeTransferFrom(address,address,uint256)") + w32(f) + w32(t) + w32(TOKEN); plain721 = lambda f, t: sel("transferFrom(address,address,uint256)") + w32(f) + w32(t) + w32(TOKEN)
    send1155 = lambda f, t: sel("safeTransferFrom(address,address,uint256,uint256,bytes)") + w32(f) + w32(t) + w32(ID) + w32(1) + w32(160) + w32(0)
    al = main("eth_createAccessList", [{"from": owner, "to": NFT, "data": hx(safe721(addr(owner), bytes.fromhex("77" * 20)))}, "latest"])["accessList"]
    al2 = main("eth_createAccessList", [{"from": HOLDER, "to": MULTI, "data": hx(send1155(addr(HOLDER), bytes.fromhex("77" * 20)))}, "latest"])["accessList"]
    slots = become(al, addr(owner), o.addr, inner=held + 1)
    for a_, d_ in become(al2, addr(HOLDER), o.addr, ids=[ID]).items(): slots.setdefault(a_, {}).update(d_)
    clone([e for e in al + al2 if e["address"].lower() in (NFT, MULTI)], slots); N_, M_ = CLONES[NFT], CLONES[MULTI]
    owns = lambda: "0x" + rpc("eth_call", [{"to": hx(N_), "data": hx(sel("ownerOf(uint256)") + w32(TOKEN))}, "latest"])[-40:]; has = lambda a: int(rpc("eth_call", [{"to": hx(M_), "data": hx(sel("balanceOf(address,uint256)") + w32(a) + w32(ID))}, "latest"]), 16)
    assert owns() == o.hex and has(o.addr) > 0, "our account does not hold the tokens on the copy"
    okk = lambda r: bool(r[0]) and r[0]["status"] == "0x1"
    r = legacy_tx(o, N_, 0, safe721(o.addr, m1.addr), 600_000); check("T1", "ERC-721 safeTransferFrom to a migrated account whose code has no receiver function: refused", not okk(r) and owns() == o.hex, reverts(o.hex, N_, safe721(o.addr, m1.addr))[-60:])
    r = legacy_tx(o, N_, 0, plain721(o.addr, m1.addr), 600_000); check("T2", "the same token with transferFrom, which asks nothing: received", okk(r) and owns() == m1.hex)
    rc, err = as_account(m1, N_, safe721(m1.addr, m2.addr)); check("T3", "the migrated account sends it on, with safeTransferFrom, to a migrated account whose code has the receiver functions: received", rc and statuses(rc) == [1] * 3 and owns() == m2.hex, err or "gas %d" % int(rc["gasUsed"], 16))
    r = legacy_tx(o, M_, 0, send1155(o.addr, m1.addr), 600_000); check("T4", "ERC-1155 transfer to the account without receiver functions: refused. ERC-1155 has no other way to transfer", not okk(r) and has(m1.addr) == 0, reverts(o.hex, M_, send1155(o.addr, m1.addr))[-70:])
    r = legacy_tx(o, M_, 0, send1155(o.addr, m2.addr), 600_000); check("T5", "ERC-1155 transfer to the account with receiver functions: received", okk(r) and has(m2.addr) == 1)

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
