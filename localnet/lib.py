"""Helpers for running the test flow on a local chain: RPC, secp256k1 signing, a small EVM assembler, the TEST
delegate, and transaction builders. Test code: the keys are derived from fixed strings and the delegate is not a wallet."""
import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow as F
URL = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
RUN = str(int(time.time()))    # fresh test accounts on every run
def rpc(m, p):
    req = urllib.request.Request(URL, json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(), {"content-type": "application/json", "user-agent": "curl/8"})
    try: r = json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e: raise RuntimeError("HTTP %d from the node: %s" % (e.code, e.read()[:200].decode("utf-8", "replace")))   # some nodes answer a failed call this way
    if "error" in r: raise RuntimeError(r["error"].get("message", str(r["error"])))
    return r["result"]
def wait(h):
    for _ in range(400):
        try: r = rpc("eth_getTransactionReceipt", [h])
        except RuntimeError: r = None
        if r: return r
        time.sleep(0.4)
    raise RuntimeError("no receipt for " + h)
def hx(b): return "0x" + b.hex()
def code(a): return rpc("eth_getCode", [a if isinstance(a, str) else hx(a), "latest"])
def nonce(a): return int(rpc("eth_getTransactionCount", [hx(a), "latest"]), 16)
CHAIN = int(rpc("eth_chainId", []), 16)
# --- secp256k1
P = 2**256 - 2**32 - 977; N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798, 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
def _add(a, b):
    if a is None: return b
    if b is None: return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0: return None
    l = (3 * a[0] * a[0] * pow(2 * a[1], -1, P) if a == b else (b[1] - a[1]) * pow(b[0] - a[0], -1, P)) % P
    x = (l * l - a[0] - b[0]) % P
    return (x, (l * (a[0] - x) - a[1]) % P)
def _mul(k, pt):
    r = None
    while k:
        if k & 1: r = _add(r, pt)
        pt = _add(pt, pt); k >>= 1
    return r
def ecsign(priv, digest):
    z = int.from_bytes(digest, "big"); k = int.from_bytes(F.keccak(priv.to_bytes(32, "big") + digest), "big") % N or 1
    R = _mul(k, G); r = R[0] % N; s = pow(k, -1, N) * (z + r * priv) % N; v = R[1] & 1
    if s > N // 2: s, v = N - s, v ^ 1
    return v, r, s
class Account:
    def __init__(self, label, priv=None):
        self.priv = priv or int.from_bytes(F.keccak(b"pq-access-layer-analysis local " + (label + RUN).encode()), "big") % N
        pub = _mul(self.priv, G)
        self.addr = F.keccak(pub[0].to_bytes(32, "big") + pub[1].to_bytes(32, "big"))[12:]
        self.hex = hx(self.addr)
    def fund(self, eth=None):
        st = pay(self.addr, int((eth or FUND_ETH) * 10**18))
        assert st["status"] == "0x1"
    def secp_proof(self, digest):
        v, r, s = ecsign(self.priv, digest); return bytes([v]) + r.to_bytes(32, "big") + s.to_bytes(32, "big")
    def ecrecover_input(self, digest):
        v, r, s = ecsign(self.priv, digest); return hx(digest + (27 + v).to_bytes(32, "big") + r.to_bytes(32, "big") + s.to_bytes(32, "big"))
# --- who pays for funding and deployments
# On a developer-mode node: its unlocked account. On a shared network: a key of your own that you funded from the
# faucet, kept in .cache/funder.key (run `python3 localnet/lib.py` to create it and print its address).
FUND_ETH = float(os.environ.get("FUND_ETH", "1"))
MAX_FEE = int(float(os.environ.get("MAX_FEE_ETH", "0.03")) * 10**18)
KEYFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "funder.key")
def funder():
    if not os.path.exists(KEYFILE):
        os.makedirs(os.path.dirname(KEYFILE), exist_ok=True)
        with open(KEYFILE, "w") as f: f.write(os.urandom(32).hex())
        os.chmod(KEYFILE, 0o600)
    return Account("funder", int(open(KEYFILE).read().strip(), 16) % N)
_unlocked = [] if os.environ.get("FUNDER") else rpc("eth_accounts", [])
DEV = _unlocked[0] if _unlocked else None
def pay(to, value=0, data=b"", gas_limit=400_000):
    """Send an ordinary transaction from the paying account and return its receipt. `to` None deploys."""
    if DEV:
        tx = {"from": DEV, "value": hex(value), "data": hx(data), "gas": hex(gas_limit)}
        if to: tx["to"] = hx(to)
        return wait(rpc("eth_sendTransaction", [tx]))
    f = funder(); price = int(float(os.environ["PAY_GAS_GWEI"]) * 10**9) if os.environ.get("PAY_GAS_GWEI") else int(rpc("eth_gasPrice", []), 16) * 2 + 10**9
    body = [int(rpc("eth_getTransactionCount", [f.hex, "pending"]), 16), price, gas_limit, to or b"", value, data]
    v, r, s = ecsign(f.priv, F.keccak(F.rlp(body + [CHAIN, 0, 0])))
    return wait(rpc("eth_sendRawTransaction", [hx(F.rlp(body + [CHAIN * 2 + 35 + v, r, s]))]))
def ecrecover(inp): return rpc("eth_call", [{"to": "0x" + "00" * 19 + "01", "data": inp}, "latest"])
# --- assembler
OPS = dict(STOP=0x00, EQ=0x14, ISZERO=0x15, SHR=0x1c, ADDRESS=0x30, CALLER=0x33, CALLDATALOAD=0x35, CALLDATASIZE=0x36, CODECOPY=0x39,
           POP=0x50, SLOAD=0x54, SSTORE=0x55, JUMP=0x56, JUMPI=0x57, JUMPDEST=0x5b, DUP1=0x80, RETURN=0xf3, REVERT=0xfd,
           SETSELFDELEGATE=0xa7, APPROVE=0xaa, TXPARAM=0xb0, FRAMEPARAM=0xb3, HASCLAIM=0xb4)
def asm(src):
    toks = [t for line in src.splitlines() for t in line.split(";")[0].split()]
    labels, out = {}, []
    for final in (False, True):
        out = bytearray()
        for t in toks:
            if t.endswith(":"): labels[t[:-1]] = len(out); out.append(OPS["JUMPDEST"])
            elif t.startswith("@"): out += bytes([0x61]) + labels.get(t[1:], 0).to_bytes(2, "big")
            elif t.startswith("0x"): b = bytes.fromhex(t[2:]); out += bytes([0x5f + len(b)]) + b
            else: out.append(OPS[t])
    return bytes(out)
SEL_SETKEY, SEL_RETIRE = F.keccak(b"setKey(bytes32)")[:4], F.keccak(b"retireEcdsa(address)")[:4]
DELEGATE_SRC = f"""
    CALLER 0xaa EQ @validate JUMPI            ; a VERIFY frame: the caller is ENTRY_POINT
    CALLDATASIZE ISZERO @stop JUMPI           ; a plain transfer
    CALLER ADDRESS EQ ISZERO @fail JUMPI      ; functions only from the account itself (SENDER frames)
    0x00 CALLDATALOAD 0xe0 SHR
    DUP1 0x{SEL_SETKEY.hex()} EQ @setkey JUMPI
    DUP1 0x{SEL_RETIRE.hex()} EQ @retire JUMPI
    @fail JUMP
  validate:
    0x08 TXPARAM 0x00 SLOAD                   ; [sigHash, key]
    DUP1 ISZERO @boot JUMPI
    0x81a3 HASCLAIM                           ; HASCLAIM(LEANSPHINCS_VERIFIER, key, sigHash)
  check:
    ISZERO @fail JUMPI
    0x06 0x0a TXPARAM FRAMEPARAM              ; the scope this frame may approve
    0x00 0x00 APPROVE
  boot:                                       ; no key stored yet: accept the account's own secp256k1 claim, once
    POP ADDRESS 0x81a1 HASCLAIM
    @check JUMP
  setkey:
    POP
    0x00 SLOAD ISZERO ISZERO @fail JUMPI      ; a key is already stored
    0x08 TXPARAM 0x04 CALLDATALOAD 0x81a3 HASCLAIM ISZERO @fail JUMPI
    0x04 CALLDATALOAD 0x00 SSTORE STOP
  retire:
    POP 0x04 CALLDATALOAD SETSELFDELEGATE
  stop: STOP
  fail: 0x00 0x00 REVERT
"""
DELEGATE_RUNTIME = asm(DELEGATE_SRC)
def deploy(runtime):
    init = asm(f"0x{len(runtime):04x} DUP1 0x000d 0x00 CODECOPY 0x00 RETURN")
    assert len(init) == 13, len(init)
    rc = pay(None, 0, init + runtime, 3_000_000)
    assert rc["status"] == "0x1" and code(rc["contractAddress"]) == hx(runtime), ("deploy failed", rc["status"], code(rc["contractAddress"]))
    return bytes.fromhex(rc["contractAddress"][2:]), rc
# --- frame transactions
# A proof frame is charged its full execution limit, so the limit is set to the minimum the node accepts:
# the verifier's cost plus 100 for entering the frame (3,100 for secp256k1, 21,300 for leanSPHINCS).
def frame_tx(acct, frames, signers):
    """signers: list of (frame index, function digest -> proof). Proof frames are built with a placeholder of the right length."""
    tx = {"chain_id": CHAIN, "nonce": nonce(acct.addr), "sender": acct.addr, "max_fee": MAX_FEE, "max_priority_fee_per_gas": 10**9, "frames": frames}
    assert not F.static_problems(tx), F.static_problems(tx)
    sh = F.sig_hash_of(F.unrlp(F.encode(tx), 1)[0])
    for i, fn in signers:
        f = frames[i]; proof = fn(sh); assert len(proof) == len(f[5]) - 64, (len(proof), len(f[5]) - 64); f[5] = f[5][:64] + proof
    return F.encode(tx), sh
def send(raw):
    try: h = rpc("eth_sendRawTransaction", [hx(raw)])
    except RuntimeError as e: return None, str(e)
    try: return wait(h), None
    except RuntimeError: return None, "accepted by the node (%s...) but not included after %d s" % (h[:12], 160)
def statuses(rc): return [int(f["status"], 16) for f in rc.get("frameReceipts", [])]
def gas(rc):
    """(execution, state) gas per frame. Clients do not agree on the shape of a frame receipt yet, so read what is there:
    executionGasUsed and stateGasUsed; or gasUsed alone; or gasUsed as an [execution, state] pair or object."""
    out = []
    for f in rc.get("frameReceipts", []):
        g, num = f.get("gasUsed"), lambda v: int(v, 16) if isinstance(v, str) else int(v or 0)
        if isinstance(g, (list, tuple)) and len(g) == 2: out.append((num(g[0]), num(g[1])))
        elif isinstance(g, dict): out.append((num(g.get("execution")), num(g.get("state"))))
        else: out.append((num(f.get("executionGasUsed", g)), num(f.get("stateGasUsed"))))
    return out
def secp_frame(acct, limit=3_100): return F.frame(F.PROOF, 0, F.SECP256K1_VERIFIER, limit, 0, bytes(12) + acct.addr + bytes(32) + bytes(65))
def pq_frame(key, pk, limit=21_300): return F.frame(F.PROOF, 0, F.LEANSPHINCS_VERIFIER, limit, 0, key + bytes(32) + pk + bytes(5646))
def verify_frame(): return F.frame(F.VERIFY, F.APPROVE_EXECUTION_AND_PAYMENT, None, 60_000, 250_000, b"")
RESULTS = []
def check(ident, what, ok, detail=""):
    RESULTS.append((ident, what, bool(ok), detail)); print("%-4s %-4s %s%s" % (ident, "PASS" if ok else "FAIL", what, " | " + detail if detail else ""))

if __name__ == "__main__":
    f = funder()
    print("paying account:", DEV or f.hex, "(the node's unlocked account)" if DEV else "(your key in .cache/funder.key)")
    print("balance:", int(rpc("eth_getBalance", [DEV or f.hex, "latest"]), 16) / 1e18, "ETH on chain", CHAIN)
