"""The migration with contracts written by others: the account and the migrator of argotorg/pq-contracts, in the three
builds that repository publishes (classic Solidity, Fe, Core Solidity). Their bytecode is deployed as published.

    git clone https://github.com/argotorg/pq-contracts localnet/.cache/pq-contracts
    git -C localnet/.cache/pq-contracts checkout 60460fe30ad947d4f34fa2c2f78497ec834333e9

    K1   one type 4 transaction: delegate to the migrator, which stores the key and executes SETSELFDELEGATE
    K2   a frame transaction signed by the new key
    K3   a frame transaction with only a secp256k1 proof of the old key
    K4   (Solidity build) the account holds 100 USDC, migrates and sends 40
    K5   (Solidity build) a USDC permit signed by the new key: this account has no isValidSignature
Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
REPO = os.environ.get("PQ_CONTRACTS", os.path.join(HERE, ".cache", "pq-contracts"))
if not os.path.isdir(REPO): sys.exit(__doc__)
code_of = lambda path: bytes.fromhex(open(os.path.join(REPO, path)).read().strip().removeprefix("0x"))
BUILDS = [("classic Solidity", "account/solidity/build/LeanAccountTemplate.viair-opt.runtime.hex", "migrator/solidity/build/LeanMigrator.viair-opt.runtime.hex"),
          ("Fe", "account/fe/build/lean_account.sonatina-o2.runtime.hex", "migrator/fe/build/lean_migrator.sonatina-o2.runtime.hex"),
          ("Core Solidity", "account/core-solidity/build/lean_account.sonatina-o2.runtime.hex", "migrator/core-solidity/build/lean_migrator.sonatina-o2.runtime.hex")]
def migrate_with(a, migrator, account):   # the authorization names the migrator; the call to the account itself carries the key and the account code's address
    n = nonce(a.addr); v, r, s = ecsign(a.priv, k(b"\x05" + F.rlp([CHAIN, migrator, n + 1])))
    body = [CHAIN, n, 10**9, int(rpc("eth_gasPrice", []), 16) * 2 + 10**9, 300_000, a.addr, 0, KEY + w32(account), [], [[CHAIN, migrator, n + 1, v, r, s]]]
    v2, r2, s2 = ecsign(a.priv, k(b"\x04" + F.rlp(body))); return send(b"\x04" + F.rlp(body + [v2, r2, s2]))
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"; U = 10**6; xfer = lambda to, n: sel("transfer(address,uint256)") + w32(to) + w32(n)
for name, acc, mig in BUILDS:
    print("\n" + name); ACC, _ = deploy(code_of(acc)); MIG, _ = deploy(code_of(mig)); a = Account("pqc-" + name); a.fund(); to = Account("pqc-to-" + name).addr; tag = " (%s)" % name
    if name == "classic Solidity":   # this account also holds 100 USDC in the real USDC contract
        al = main("eth_createAccessList", [{"from": a.hex, "to": USDC, "data": hx(xfer(to, 0))}, "latest"])["accessList"]
        _ds = bytes.fromhex(main("eth_call", [{"to": USDC, "data": "0x3644e515"}, "latest"])[2:]); pm = lambda sig: sel("permit(address,address,uint256,uint256,bytes)") + dyn([w32(a.addr), w32(SPENDER), w32(5 * U), w32(2**48)], sig)
        al += main("eth_createAccessList", [{"from": RELAYER, "to": USDC, "data": hx(pm(sig65(a, k(b"\x19\x01" + _ds + k(PERMIT_T + w32(a.addr) + w32(SPENDER) + w32(5 * U) + w32(0) + w32(2**48))))))}, "latest"])["accessList"]
        merged = {}
        for e in al: merged.setdefault(e["address"].lower(), set()).update(e["storageKeys"])
        clone([{"address": x, "storageKeys": sorted(s)} for x, s in merged.items()], {USDC: {hx(k(w32(a.addr) + w32(9))): w32(100 * U)}}); C_ = CLONES[USDC]
        usdc = lambda x: int(rpc("eth_call", [{"to": hx(C_), "data": hx(sel("balanceOf(address)") + w32(x))}, "latest"]), 16) / U
    rc, err = migrate_with(a, MIG, ACC)
    check("K1", "one type 4 transaction with their migrator: key stored, old key retired, account runs their code" + tag, rc and rc["status"] == "0x1" and code(a.hex) == "0xef0101" + ACC.hex() and slot0(a) == hx(KEY), err or "gas %d" % int(rc["gasUsed"], 16))
    before = int(rpc("eth_getBalance", [hx(to), "latest"]), 16)
    rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, to, 30_000, 200_000, b"", 1)], [(0, pqp)])[0])
    check("K2", "a frame transaction signed by the new key is approved by their account" + tag, rc and statuses(rc) == [1] * 3 and int(rpc("eth_getBalance", [hx(to), "latest"]), 16) == before + 1, err or "gas %d" % int(rc["gasUsed"], 16))
    rc, err = send(frame_tx(a, [secp_frame(a), verify_frame(), F.frame(F.SENDER, 0, to, 30_000, 200_000, b"", 1)], [(0, a.secp_proof)])[0])
    check("K3", "a frame transaction with only a proof of the old key is not approved" + tag, not (rc and statuses(rc) == [1] * 3) and int(rpc("eth_getBalance", [hx(to), "latest"]), 16) == before + 1, err or "frames %s" % statuses(rc))
    if name == "classic Solidity":
        rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, C_, 150_000, 200_000, xfer(to, 40 * U))], [(0, pqp)])[0])
        check("K4", "the account's 100 USDC are still there and it sends 40 with the new key", rc and statuses(rc) == [1] * 3 and usdc(a.addr) == 60 and usdc(to) == 40, err or "balances %g / %g" % (usdc(a.addr), usdc(to)))
        ds = bytes.fromhex(rpc("eth_call", [{"to": hx(C_), "data": "0x3644e515"}, "latest"])[2:]); d = k(b"\x19\x01" + ds + k(PERMIT_T + w32(a.addr) + w32(SPENDER) + w32(5 * U) + w32(0) + w32(2**48)))
        pay(C_, 0, pm(PK + pq.sign(d)), 2_000_000); allow = int(rpc("eth_call", [{"to": hx(C_), "data": hx(sel("allowance(address,address)") + w32(a.addr) + w32(SPENDER))}, "latest"]), 16)
        check("K5", "a USDC permit signed by the new key is refused: this account does not answer isValidSignature", allow == 0)
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-pq-contracts-%d.json" % CHAIN), "w"), indent=1)
