"""A user with 100 USDC migrates and keeps it.

The account is a plain account holding 100 USDC in the real USDC contract (code and state copied from mainnet, the balance
written in). It migrates in one frame transaction (EIP-8141, leanSPHINCS key, ECDSA key retired), then moves its USDC.
Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"; U = 10**6
user = Account("ua-user"); friend = Account("ua-friend").addr; user.fund()
xfer = lambda to, n: sel("transfer(address,uint256)") + w32(to) + w32(n)
# state to copy: what a transfer from this account reads on mainnet; the balance is written into USDC's balance mapping (slot 9)
al = main("eth_createAccessList", [{"from": user.hex, "to": USDC, "data": hx(xfer(friend, 0))}, "latest"])["accessList"]
# a permit reads more (a linked library): add what a permit signed by this account reads on mainnet
_ds = bytes.fromhex(main("eth_call", [{"to": USDC, "data": "0x3644e515"}, "latest"])[2:]); _sp = bytes.fromhex("22" * 20); PT = k(b"Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)")
_d = k(b"\x19\x01" + _ds + k(PT + w32(user.addr) + w32(_sp) + w32(5 * U) + w32(0) + w32(2**48)))
al += main("eth_createAccessList", [{"from": "0x" + "11" * 20, "to": USDC, "data": hx(sel("permit(address,address,uint256,uint256,bytes)") + dyn([w32(user.addr), w32(_sp), w32(5 * U), w32(2**48)], sig65(user, _d)))}, "latest"])["accessList"]
merged = {}
for e in al: merged.setdefault(e["address"].lower(), set()).update(e["storageKeys"])
al = [{"address": a, "storageKeys": sorted(s)} for a, s in merged.items()]
clone(al, {USDC: {hx(k(w32(user.addr) + w32(9))): w32(100 * U)}}); C = CLONES[USDC]
bal = lambda a: int(rpc("eth_call", [{"to": hx(C), "data": hx(sel("balanceOf(address)") + w32(a))}, "latest"]), 16) / U
check("U1", "before: a plain account holding 100 USDC", code(user.hex) == "0x" and bal(user.addr) == 100, "balance %g" % bal(user.addr))
rc, err = send(frame_tx(user, [secp_frame(user), pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, F.ATOMIC_BATCH_FLAG, None, 40_000, 250_000, F.SET_DELEGATE_SELECTOR + D), F.frame(F.SENDER, 0, None, 80_000, 120_000, SEL_SETKEY + KEY)], [(0, user.secp_proof), (1, pqp)])[0])
check("U2", "migrated in one frame transaction: leanSPHINCS key stored, ECDSA key retired", rc and statuses(rc) == [1] * 5 and code(user.hex) == "0xef0101" + D.hex() and slot0(user) == hx(KEY), err or "gas %d" % int(rc["gasUsed"], 16))
check("U3", "same address, the 100 USDC are still there", bal(user.addr) == 100, "balance %g" % bal(user.addr))
rc, err = send(frame_tx(user, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, C, 150_000, 200_000, xfer(friend, 40 * U))], [(0, pqp)])[0])
check("U4", "sends 40 USDC with the new key only", rc and statuses(rc) == [1] * 3 and bal(user.addr) == 60 and bal(friend) == 40, err or "gas %d, balances %g / %g" % (int(rc["gasUsed"], 16), bal(user.addr), bal(friend)))
body = [nonce(user.addr), int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 200_000, C, 0, xfer(friend, 60 * U)]
v, r, s = ecsign(user.priv, k(F.rlp(body + [CHAIN, 0, 0]))); rc, err = send(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))
check("U5", "the old key can no longer move them: an ordinary transaction signed by it is refused", rc is None and bal(user.addr) == 60, err or "included")
ds = bytes.fromhex(rpc("eth_call", [{"to": hx(C), "data": "0x3644e515"}, "latest"])[2:]); SPENDER = bytes.fromhex("22" * 20)
d = k(b"\x19\x01" + ds + k(k(b"Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)") + w32(user.addr) + w32(SPENDER) + w32(5 * U) + w32(0) + w32(2**48)))
allow = lambda: int(rpc("eth_call", [{"to": hx(C), "data": hx(sel("allowance(address,address)") + w32(user.addr) + w32(SPENDER))}, "latest"]), 16) / U
pay(C, 0, sel("permit(address,address,uint256,uint256,bytes)") + dyn([w32(user.addr), w32(SPENDER), w32(5 * U), w32(2**48)], sig65(user, d)), 2_000_000)
check("U6", "a permit signed by the old key is refused", allow() == 0)
pay(C, 0, sel("permit(address,address,uint256,uint256,bytes)") + dyn([w32(user.addr), w32(SPENDER), w32(5 * U), w32(2**48)], PK + pq.sign(d)), 2_000_000)
check("U7", "a permit signed by the new key is accepted (USDC asks the account through isValidSignature)", allow() == 5)
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-user-assets-%d.json" % CHAIN), "w"), indent=1)
