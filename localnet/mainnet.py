"""Copy real mainnet contracts onto the test chain (MAINNET_RPC), and small ABI helpers. Uses verified.py."""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verified import *
MAINNET = os.environ.get("MAINNET_RPC", "https://ethereum-rpc.publicnode.com")
def main(m, p):
    req = urllib.request.Request(MAINNET, json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(), {"content-type": "application/json", "user-agent": "curl/8"})
    r = json.load(urllib.request.urlopen(req, timeout=30))
    if "error" in r: raise RuntimeError(r["error"].get("message", str(r["error"])))
    return r["result"]
k = F.keccak; addr = lambda h: bytes.fromhex(h[2:]); sel = lambda s: k(s.encode())[:4]
RELAYER = "0x" + "11" * 20; SPENDER = bytes.fromhex("22" * 20); DEADLINE = 2**48 - 1; VALUE = 10**18
CLONES = {}   # mainnet address -> address on the test chain
def clone(access_list, extra={}, value={}):
    """Copy every contract of a mainnet access list with the storage slots listed. A contract is copied after the ones it
    names, in its code (a linked library) or in its storage (a proxy's implementation), and those addresses are rewritten.
    `extra` adds or replaces slots, `value` gives a copy ETH."""
    todo = {}
    for e in access_list:
        a = e["address"].lower(); c = main("eth_getCode", [a, "latest"])
        if a not in CLONES and c != "0x":
            todo[a] = (bytes.fromhex(c[2:]), {key: bytes.fromhex(main("eth_getStorageAt", [a, key, "latest"])[2:]).rjust(32, b"\0") for key in e["storageKeys"]})
            todo[a][1].update(extra.get(a, {}))
    stores = lambda a, other: any(v[12:] == addr(other) for v in todo[a][1].values())
    names = lambda a, other: addr(other) in todo[a][0] or stores(a, other)
    free = lambda f: next((x for x in todo if not any(f(x, o) for o in todo if o != x)), None)
    while todo:   # two contracts that name each other: the one that names the other only in its code goes first, unrewritten
        a = free(names) or free(stores) or next(iter(todo)); runtime, slots = todo.pop(a); init = b""
        for src, dst in CLONES.items(): runtime = runtime.replace(addr(src), dst)
        for key, v in slots.items():
            if v[12:] in map(addr, CLONES) and v[:12] == bytes(12): v = bytes(12) + CLONES[hx(v[12:])]
            if any(v): init += b"\x7f" + v + b"\x7f" + bytes.fromhex(key[2:]) + b"\x55"
        n = len(runtime).to_bytes(3, "big"); init += b"\x62" + n + b"\x62" + (len(init) + 16).to_bytes(3, "big") + b"\x5f\x39\x62" + n + b"\x5f\xf3"
        rc = pay(None, value.get(a, 0), init + runtime, 60_000_000)
        assert rc["status"] == "0x1" and code(rc["contractAddress"]) == hx(runtime), ("copy failed", a, rc["status"])
        CLONES[a] = addr(rc["contractAddress"]); print("   copied %s: %d bytes, %d slots, %d gas" % (a, len(runtime), len(slots), int(rc["gasUsed"], 16)))
def become(access_list, holder, ours):
    """Extra slots that put `ours` in the place of a real mainnet `holder`: its entries in mappings keyed by address, and the slots that store its address."""
    extra = {}
    for e in access_list:
        a = e["address"].lower()
        for key in e["storageKeys"]:
            v = bytes.fromhex(main("eth_getStorageAt", [a, key, "latest"])[2:]).rjust(32, b"\0")
            if v[12:] == holder: extra.setdefault(a, {})[key] = v[:12] + ours
            for i in range(64):
                if key == hx(k(w32(holder) + w32(i))): extra.setdefault(a, {})[hx(k(w32(ours) + w32(i)))] = v
    return extra
def sig65(acct, digest):
    v, r, s = ecsign(acct.priv, digest); return r.to_bytes(32, "big") + s.to_bytes(32, "big") + bytes([27 + v])
def vrs(acct, digest):
    v, r, s = ecsign(acct.priv, digest); return w32(27 + v) + w32(r) + w32(s)
def dyn(head_words, blob): h = b"".join(head_words); return h + w32(len(h) + 32) + w32(len(blob)) + blob + bytes(-len(blob) % 32)
PERMIT_T = k(b"Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)")
def erc20_digest(ds, owner): return k(b"\x19\x01" + ds + k(PERMIT_T + w32(owner) + w32(SPENDER) + w32(VALUE) + w32(0) + w32(DEADLINE)))
def erc20_allowance(call, c, owner): return int(call({"to": hx(c), "data": hx(sel("allowance(address,address)") + w32(owner) + w32(SPENDER))}), 16)
