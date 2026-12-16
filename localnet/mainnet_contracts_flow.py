"""Real mainnet contracts on a Hegotá chain: what a signer loses when it migrates.

For each contract: its runtime code and the storage its `permit` reads are copied from mainnet (MAINNET_RPC) to a new
address on the test chain. The same `permit` is then tried with three signers:
    today      a plain account, called on mainnet itself (eth_call): the behaviour before the fork
    plain      a plain account, on the Hegotá chain
    migrated   an account migrated to the delegate of verified.py: with its old ECDSA key, then with its new key
               through isValidSignature (ERC-1271) where the contract offers that path
Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mainnet import *
# --- the contracts. Each gives: the EIP-712 domain separator on a chain, the digest, the calls, and how to read the result.
UNI, USDC, PERMIT2 = "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "0x000000000022d473030f116ddee9f6b43ac78ba3"
STETH = "0xae7ab96520de3a18e5e111b5eaab095312d7fe84"
def ds_getter(call, c): return bytes.fromhex(call({"to": hx(c), "data": "0x3644e515"})[2:])
def uni_ds(call, c, chain): return k(k(b"EIP712Domain(string name,uint256 chainId,address verifyingContract)") + k(b"Uniswap") + w32(chain) + w32(c))
P2_DETAILS_T = k(b"PermitDetails(address token,uint160 amount,uint48 expiration,uint48 nonce)")
P2_SINGLE_T = k(b"PermitSingle(PermitDetails details,address spender,uint256 sigDeadline)PermitDetails(address token,uint160 amount,uint48 expiration,uint48 nonce)")
P2_TOKEN = addr(USDC); p2_details = w32(P2_TOKEN) + w32(VALUE) + w32(DEADLINE) + w32(0)
CONTRACTS = [
 dict(name="UNI token (Uniswap)", at=UNI, kind="immutable, ecrecover only", ds=uni_ds, digest=erc20_digest,
      ecdsa=lambda o, a, d: sel("permit(address,address,uint256,uint256,uint8,bytes32,bytes32)") + w32(o) + w32(SPENDER) + w32(VALUE) + w32(DEADLINE) + vrs(a, d),
      erc1271=None, result=lambda call, c, o: erc20_allowance(call, c, o) == VALUE),
 dict(name="USDC (Circle)", at=USDC, kind="upgradeable, ecrecover with ERC-1271 for accounts with code", ds=lambda call, c, chain: ds_getter(call, c), digest=erc20_digest,
      ecdsa=lambda o, a, d: sel("permit(address,address,uint256,uint256,uint8,bytes32,bytes32)") + w32(o) + w32(SPENDER) + w32(VALUE) + w32(DEADLINE) + vrs(a, d),
      erc1271=lambda o, blob: sel("permit(address,address,uint256,uint256,bytes)") + dyn([w32(o), w32(SPENDER), w32(VALUE), w32(DEADLINE)], blob),
      result=lambda call, c, o: erc20_allowance(call, c, o) == VALUE),
 dict(name="Permit2 (Uniswap)", at=PERMIT2, kind="immutable, ecrecover with ERC-1271 for accounts with code", ds=lambda call, c, chain: ds_getter(call, c),
      digest=lambda ds, o: k(b"\x19\x01" + ds + k(P2_SINGLE_T + k(P2_DETAILS_T + p2_details) + w32(SPENDER) + w32(DEADLINE))),
      ecdsa=lambda o, a, d: sel("permit(address,((address,uint160,uint48,uint48),address,uint256),bytes)") + dyn([w32(o), p2_details, w32(SPENDER), w32(DEADLINE)], sig65(a, d)),
      erc1271=lambda o, blob: sel("permit(address,((address,uint160,uint48,uint48),address,uint256),bytes)") + dyn([w32(o), p2_details, w32(SPENDER), w32(DEADLINE)], blob),
      result=lambda call, c, o: int(call({"to": hx(c), "data": hx(sel("allowance(address,address,address)") + w32(o) + w32(P2_TOKEN) + w32(SPENDER))})[2:66], 16) == VALUE),
 dict(name="stETH (Lido)", at=STETH, kind="upgradeable, ERC-1271 for accounts with code, but permit takes only v, r, s: 65 bytes", ds=lambda call, c, chain: ds_getter(call, c), digest=erc20_digest,
      ecdsa=lambda o, a, d: sel("permit(address,address,uint256,uint256,uint8,bytes32,bytes32)") + w32(o) + w32(SPENDER) + w32(VALUE) + w32(DEADLINE) + vrs(a, d),
      erc1271=None, result=lambda call, c, o: erc20_allowance(call, c, o) == VALUE),
]
only = os.environ.get("ONLY")
main_call = lambda tx: main("eth_call", [tx, "latest"]); test_call = lambda tx: rpc("eth_call", [tx, "latest"])
def tried(c, data, owner):
    rc = pay(c, 0, data, 2_000_000); return rc["status"] == "0x1" and ct["result"](test_call, c, owner.addr), int(rc["gasUsed"], 16)
plain = Account("mc-plain"); mig = Account("mc-migrated"); mig.fund(); migrate(mig)
for n, ct in enumerate(CONTRACTS, 1):
    if only and not any(x in ct["name"].lower() for x in only.lower().split(",")): continue
    print("\n%s  [%s]" % (ct["name"], ct["kind"])); real = addr(ct["at"]); i = "R%d" % n
    # today, on mainnet: the call is simulated there, and its access list says which state to copy
    d = ct["digest"](ct["ds"](main_call, real, 1), plain.addr); tx = {"from": RELAYER, "to": ct["at"], "data": hx(ct["ecdsa"](plain.addr, plain, d))}
    try: main_call(tx); today = True
    except RuntimeError as e: today = False; print("   mainnet:", e)
    check(i + "a", "today, on mainnet: permit signed by a plain account is accepted", today)
    clone(main("eth_createAccessList", [tx, "latest"])["accessList"]); c = CLONES[ct["at"]]
    ds = ct["ds"](test_call, c, CHAIN)
    ok, g = tried(c, ct["ecdsa"](plain.addr, plain, ct["digest"](ds, plain.addr)), plain)
    check(i + "b", "Hegotá chain, plain account: accepted", ok, "gas %d" % g)
    d = ct["digest"](ds, mig.addr); ok, g = tried(c, ct["ecdsa"](mig.addr, mig, d), mig)
    check(i + "c", "Hegotá chain, migrated account, signature of the old key: rejected", not ok, "gas %d" % g)
    if ct["erc1271"]:
        ok, g = tried(c, ct["erc1271"](mig.addr, PK + pq.sign(d)), mig)
        check(i + "d", "Hegotá chain, migrated account, signature of the new key through isValidSignature: accepted", ok, "gas %d" % g)
    else: print("%-4s ---- no path for a signature of the new key in this contract: permit is lost for a migrated account" % (i + "d"))
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-mainnet-contracts-%d.json" % CHAIN), "w"), indent=1)
