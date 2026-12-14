#!/usr/bin/env python3
"""A reference for the transactions of the path `eoa-to-8141-via-7851`, to test an implementation against.

    python3 tools/flow.py --selftest             reproduce the official EIP-8141 hash vectors with this encoder
    python3 tools/flow.py --write                write the flow fixtures (paths/eoa-to-8141-via-7851/flow/*.json)
    python3 tools/flow.py --check                fail if the fixtures on disk differ from what --write produces
    python3 tools/flow.py --rpc URL --account 0x..  [--delegate 0x..]
                                                  read an account on a network and say where it is on the path

What the fixtures are: every frame transaction of variants A and B, frame by frame, with its encoding and
its signature hash. The proofs in them are PLACEHOLDERS of the right length, not valid signatures, so the
fixtures test encoding and hashing, not acceptance by a node. The signature hash does not depend on proof
bytes, so the `sigHash` of each fixture is the value a wallet has to sign.

Encoding and hashing follow EIP-8141 at commit 2a8d5a46 (requirements T-6.1, T-6.2, T-6.3).
Standard library only.
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFFICIAL = ROOT / "fixtures" / "official" / "transaction_hash_vectors.json"
FLOW_DIR = ROOT / "paths" / "eoa-to-8141-via-7851" / "flow"

FRAME_TX_TYPE = 0x06
DEFAULT, VERIFY, SENDER, PROOF = 0, 1, 2, 3
APPROVE_PAYMENT, APPROVE_EXECUTION, APPROVE_EXECUTION_AND_PAYMENT, ATOMIC_BATCH_FLAG = 0x1, 0x2, 0x3, 0x4
SECP256K1_VERIFIER = bytes.fromhex("00" * 18 + "81a1")      # provisional devnet address
LEANSPHINCS_VERIFIER = bytes.fromhex("00" * 18 + "81a3")    # provisional devnet address
SET_DELEGATE_SELECTOR = bytes.fromhex("ca5eb5e1")
MODE_NAMES = {0: "DEFAULT", 1: "VERIFY", 2: "SENDER", 3: "PROOF"}

# ---------------------------------------------------------------- Keccak-256 and RLP

_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def _f1600(a):
    for rc in _RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
        a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        a[0][0] ^= rc
    return a


def keccak(data):
    rate = 136
    p = bytearray(data)
    p.append(0x01)
    while len(p) % rate:
        p.append(0)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i: off + 8 * i + 8], "little")
        a = _f1600(a)
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def _len_prefix(n, offset):
    if n < 56:
        return bytes([offset + n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([offset + 55 + len(b)]) + b


def rlp(x):
    if isinstance(x, int):
        x = x.to_bytes((x.bit_length() + 7) // 8, "big") if x else b""
    if isinstance(x, (bytes, bytearray)):
        return bytes(x) if len(x) == 1 and x[0] < 0x80 else _len_prefix(len(x), 0x80) + bytes(x)
    body = b"".join(rlp(i) for i in x)
    return _len_prefix(len(body), 0xC0) + body


def unrlp(b, i=0):
    p = b[i]
    if p < 0x80:
        return b[i:i + 1], i + 1
    if p < 0xB8:
        n = p - 0x80
        return b[i + 1:i + 1 + n], i + 1 + n
    if p < 0xC0:
        ln = p - 0xB7
        n = int.from_bytes(b[i + 1:i + 1 + ln], "big")
        return b[i + 1 + ln:i + 1 + ln + n], i + 1 + ln + n
    if p < 0xF8:
        n, s = p - 0xC0, i + 1
    else:
        ln = p - 0xF7
        n, s = int.from_bytes(b[i + 1:i + 1 + ln], "big"), i + 1 + ln
    out, j = [], s
    while j < s + n:
        v, j = unrlp(b, j)
        out.append(v)
    return out, j


# ---------------------------------------------------------------- Frame transactions (T-6.1, T-6.2, T-6.3)

def frame(mode, flags, target, execution, state, data, value=0):
    """One frame. `target` is 20 bytes, or None for the sender."""
    return [mode, flags, target or b"", [execution, state], value, data]


def payload(tx):
    return [tx["chain_id"], [], tx["nonce"], tx["sender"], tx["frames"], [tx["max_fee"], tx["max_priority_fee_per_gas"]], []]


def encode(tx):
    return bytes([FRAME_TX_TYPE]) + rlp(payload(tx))


def _mode(f):
    return f[0] if isinstance(f[0], int) else int.from_bytes(f[0], "big")


def sig_hash_of(fields):
    """Signature hash of a decoded payload: every proof replaced by [claim, len(proof)]."""
    chain_id, nonce_keys, nonce, sender, frames, fees, blobs = fields
    elided = [[f[0], f[1], f[2], f[3], f[4], [f[5][:64], len(f[5]) - 64]] if _mode(f) == PROOF else f for f in frames]
    return keccak(bytes([FRAME_TX_TYPE]) + rlp([chain_id, nonce_keys, nonce, sender, elided, fees, blobs]))


def tx_hash_of(fields):
    proofs = [f[5][64:] for f in fields[4] if _mode(f) == PROOF]
    witness = keccak(b"".join(keccak(p) for p in proofs))
    return keccak(bytes([FRAME_TX_TYPE]) + rlp([sig_hash_of(fields), witness]))


def static_problems(tx):
    """The static constraints of EIP-8141 that a wallet can break. Returns a list of problems."""
    out, frames = [], tx["frames"]
    if not 1 <= len(frames) <= 64:
        out.append("between 1 and 64 frames")
    for i, f in enumerate(frames):
        mode, flags, target, limits, value, data = f
        if mode == PROOF:
            if i and frames[i - 1][0] != PROOF:
                out.append("frame %d: proof frames come first" % i)
            if flags or value or limits[1]:
                out.append("frame %d: a proof frame has flags, value and state limit of zero" % i)
            if len(data) < 64 or data[:32] == bytes(32):
                out.append("frame %d: proof data is key (32, non-zero) || msg (32) || proof" % i)
        if value and mode != SENDER:
            out.append("frame %d: value only on a SENDER frame" % i)
        if flags & APPROVE_EXECUTION and target not in (b"", tx["sender"]):
            out.append("frame %d: execution approval needs a null target or the sender" % i)
        if flags & ATOMIC_BATCH_FLAG:
            if mode == VERIFY or i + 1 >= len(frames) or frames[i + 1][0] == VERIFY:
                out.append("frame %d: an atomic batch needs a following non-VERIFY frame" % i)
        if (flags & ATOMIC_BATCH_FLAG or (i and frames[i - 1][1] & ATOMIC_BATCH_FLAG)) and flags & 0x3:
            out.append("frame %d: no approval scope inside an atomic batch" % i)
    return out


# ---------------------------------------------------------------- The flow fixtures

ACCOUNT = bytes.fromhex("00" * 17 + "0a11ce")                       # the migrating account
DELEGATE = bytes.fromhex("de1e6a7e" + "00" * 16)                    # the wallet's delegate
PK = bytes(range(36))                                               # a 36-byte leanSPHINCS public key (not a real key)
KEY = keccak(PK)                                                    # the claim key and the value the delegate stores
ZERO_MSG = bytes(32)                                                # a zero msg stands for the signature hash
SECP_PROOF = bytes(65)                                              # PLACEHOLDER for v || r || s
SPHINCS_PROOF = PK + bytes(5646)                                    # pk || PLACEHOLDER signature
SET_KEY = keccak(b"setKey(bytes32)")[:4] + KEY                      # example setup call; each wallet has its own
RETIRE = keccak(b"retireEcdsa(address)")[:4] + bytes(12) + DELEGATE  # example call that executes SETSELFDELEGATE
TRANSFER_TO = bytes.fromhex("00" * 18 + "b0b0")

LIMITS_NOTE = ("Proof frame limits are exact (requirement T-6.5). The other gas limits and the fees are illustrative, not "
               "estimated: nodes cannot yet estimate execution and state gas per frame (gap G-8).")


def secp_proof_frame():
    return frame(PROOF, 0, SECP256K1_VERIFIER, 3_100, 0, bytes(12) + ACCOUNT + ZERO_MSG + SECP_PROOF)


def sphincs_proof_frame():
    return frame(PROOF, 0, LEANSPHINCS_VERIFIER, 21_300, 0, KEY + ZERO_MSG + SPHINCS_PROOF)


def verify_frame():
    return frame(VERIFY, APPROVE_EXECUTION_AND_PAYMENT, None, 40_000, 200_000, b"")


def make_tx(chain_id, nonce, frames):
    return {"chain_id": chain_id, "nonce": nonce, "sender": ACCOUNT, "frames": frames,
            "max_fee": 10**16, "max_priority_fee_per_gas": 10**9}


def flows(chain_id):
    code_a = "0xef0100" + DELEGATE.hex()
    code_done = "0xef0101" + DELEGATE.hex()
    variant_b = [{
        "name": "B1 migrate in one transaction",
        "requirements": ["W-6.2", "W-7.2", "C-5.2", "W-5.1"],
        "signed_by": ["the account's ECDSA key (frame 0)", "the new leanSPHINCS key (frame 1)"],
        "before": {"eth_getCode(account)": "0x"},
        "tx": make_tx(chain_id, 0, [
            secp_proof_frame(),
            sphincs_proof_frame(),
            verify_frame(),
            frame(SENDER, ATOMIC_BATCH_FLAG, None, 30_000, 250_000, SET_DELEGATE_SELECTOR + DELEGATE),
            frame(SENDER, 0, None, 80_000, 100_000, SET_KEY),
        ]),
        "frame_notes": ["secp256k1 claim for the account over the signature hash; the default code approves on it",
                        "leanSPHINCS claim for the new key over the signature hash",
                        "default code: approves execution and payment",
                        "set-delegate operation, atomic with the next frame",
                        "setup call, already running the delegate: tests the claim of frame 1 and stores the key"],
        "after": {"eth_getCode(account)": code_done, "delegate's stored key": "0x" + KEY.hex(),
                  "receipt": "5 frame receipts, all status 1; payer is the account"},
    }]
    variant_a = [
        {"name": "A1 install the delegation (type 4, not a frame transaction)",
         "requirements": ["W-5.1", "W-5.2"], "signed_by": ["the account's ECDSA key"],
         "before": {"eth_getCode(account)": "0x, or 0xef0100 || an earlier delegate"},
         "tx": None,
         "frame_notes": ["An EIP-7702 transaction whose authorization names the delegate. Built with existing tooling."],
         "after": {"eth_getCode(account)": code_a}},
        {"name": "A2 store the new key",
         "requirements": ["C-5.2", "C-5.1"], "signed_by": ["the account's ECDSA key (frame 0)", "the new leanSPHINCS key (frame 1)"],
         "before": {"eth_getCode(account)": code_a, "delegate's stored key": "none"},
         "tx": make_tx(chain_id, 1, [
             secp_proof_frame(),
             sphincs_proof_frame(),
             verify_frame(),
             frame(SENDER, 0, None, 80_000, 100_000, SET_KEY),
         ]),
         "frame_notes": ["secp256k1 claim for the account: what the delegate accepts while it holds no key (open question Q-13)",
                         "leanSPHINCS claim for the new key",
                         "the delegate's validation code approves",
                         "setup call: tests the claim of frame 1 and stores the key"],
         "after": {"eth_getCode(account)": code_a, "delegate's stored key": "0x" + KEY.hex()}},
        {"name": "A3 use the new key once",
         "requirements": ["W-6.1", "C-5.1", "C-5.5"], "signed_by": ["the new leanSPHINCS key"],
         "before": {"delegate's stored key": "0x" + KEY.hex()},
         "tx": make_tx(chain_id, 2, [
             sphincs_proof_frame(),
             verify_frame(),
             frame(SENDER, 0, TRANSFER_TO, 30_000, 0, b"", value=1),
         ]),
         "frame_notes": ["leanSPHINCS claim over the signature hash",
                         "the delegate approves on HASCLAIM(LEANSPHINCS_VERIFIER, stored key, signature hash)",
                         "any action; here a transfer of 1 wei"],
         "after": {"receipt": "3 frame receipts, all status 1", "balance of 0x..b0b0": "+1 wei"}},
        {"name": "A4 retire the ECDSA key",
         "requirements": ["W-3.1", "W-7.1", "W-7.3"], "signed_by": ["the new leanSPHINCS key"],
         "before": {"eth_getCode(account)": code_a},
         "tx": make_tx(chain_id, 3, [
             sphincs_proof_frame(),
             verify_frame(),
             frame(SENDER, 0, None, 60_000, 0, RETIRE),
         ]),
         "frame_notes": ["leanSPHINCS claim over the signature hash",
                         "the delegate approves",
                         "call into the delegate function that executes SETSELFDELEGATE(delegate); the write lands when this frame ends"],
         "after": {"eth_getCode(account)": code_done}},
    ]
    return {"variant-a": variant_a, "variant-b": variant_b}


def hexs(b):
    return "0x" + b.hex()


def describe(step):
    out = {k: step[k] for k in ("name", "requirements", "signed_by", "before")}
    tx = step["tx"]
    if tx is None:
        out["transaction"] = step["frame_notes"][0]
    else:
        problems = static_problems(tx)
        assert not problems, (step["name"], problems)
        raw = encode(tx)
        fields, _ = unrlp(raw, 1)
        out["transaction"] = {
            "type": "0x06", "chain_id": tx["chain_id"], "nonce": tx["nonce"], "sender": hexs(tx["sender"]),
            "max_fee": tx["max_fee"], "max_priority_fee_per_gas": tx["max_priority_fee_per_gas"],
            "frames": [{
                "index": i, "mode": MODE_NAMES[f[0]], "flags": "0x%x" % f[1],
                "target": hexs(f[2]) if f[2] else None,
                "limits": {"execution": f[3][0], "state": f[3][1]}, "value": f[4],
                "data": hexs(f[5]) if len(f[5]) <= 200 else "%s… (%d bytes)" % (hexs(f[5][:100]), len(f[5])),
                "data_length": len(f[5]), "note": note,
            } for i, (f, note) in enumerate(zip(tx["frames"], step["frame_notes"]))],
            "sigHash": hexs(sig_hash_of(fields)),
            "rawTransaction_with_placeholder_proofs": hexs(raw),
            "rawTransaction_length": len(raw),
            "txHash_with_placeholder_proofs": hexs(tx_hash_of(fields)),
        }
    out["after"] = step["after"]
    return out


def fixture_files(chain_id=1):
    files = {}
    for variant, steps in flows(chain_id).items():
        doc = {
            "path": "eoa-to-8141-via-7851", "variant": variant, "eip_8141_commit": "2a8d5a46",
            "what_this_is": "Encoding fixtures. Proofs are placeholders of the right length, not valid signatures. "
                            "sigHash does not depend on proof bytes and is the value to sign.",
            "limits": LIMITS_NOTE,
            "test_values": {"chain_id": chain_id, "account": hexs(ACCOUNT), "delegate": hexs(DELEGATE),
                            "leansphincs_public_key": hexs(PK), "claim_key_keccak256_of_public_key": hexs(KEY),
                            "setup_call_example": "setKey(bytes32)", "retire_call_example": "retireEcdsa(address)"},
            "steps": [describe(s) for s in steps],
        }
        files[FLOW_DIR / (variant + ".json")] = json.dumps(doc, indent=2) + "\n"
    return files


# ---------------------------------------------------------------- Commands

def selftest():
    vectors = json.loads(OFFICIAL.read_text())
    bad = 0
    for v in vectors:
        raw = bytes.fromhex(v["rawTransaction"][2:])
        fields, end = unrlp(raw, 1)
        ok = (raw[0] == FRAME_TX_TYPE and end == len(raw)
              and bytes([FRAME_TX_TYPE]) + rlp(fields) == raw
              and hexs(sig_hash_of(fields)) == v["sigHash"]
              and hexs(tx_hash_of(fields)) == v["txHash"])
        bad += not ok
        print("%-28s %s" % (v["name"], "reproduced" if ok else "MISMATCH"))
    print("\nofficial vectors: %d of %d reproduced" % (len(vectors) - bad, len(vectors)))
    return 1 if bad else 0


def rpc(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, body, {"content-type": "application/json", "user-agent": "pq-access-layer-analysis"})
    with urllib.request.urlopen(req, timeout=20) as r:
        reply = json.load(r)
    if "error" in reply:
        raise RuntimeError(reply["error"])
    return reply["result"]


def classify(code):
    """Requirement W-1.1."""
    b = bytes.fromhex(code[2:])
    if not b:
        return "plain", None
    if len(b) == 23 and b[:3] == bytes.fromhex("ef0100"):
        return "ecdsa-delegated", hexs(b[3:])
    if len(b) == 23 and b[:3] == bytes.fromhex("ef0101"):
        return "ecdsa-disabled", hexs(b[3:])
    return "contract", None


def inspect(url, account, delegate):
    print("chain id:", int(rpc(url, "eth_chainId", []), 16))
    cls, current = classify(rpc(url, "eth_getCode", [account, "latest"]))
    print("account %s: %s%s" % (account, cls, " -> " + current if current else ""))
    print({"plain": "next: variant B (step 5 to 7 in one transaction), or install a delegation for variant A",
           "ecdsa-delegated": "next: variant A, from the step after A1",
           "ecdsa-disabled": "migrated: the ECDSA key is retired on this chain",
           "contract": "not on this path"}[cls])
    for label, addr in (("current delegate", current), ("proposed delegate", delegate)):
        if addr:
            d_cls, _ = classify(rpc(url, "eth_getCode", [addr, "latest"]))
            verdict = {"plain": "REFUSE: holds no code", "contract": "holds code",
                       "ecdsa-delegated": "REFUSE: is itself delegated", "ecdsa-disabled": "REFUSE: is itself delegated"}[d_cls]
            if addr.lower() == account.lower():
                verdict = "REFUSE: is the account itself"
            if int(addr, 16) < 0x10000:
                verdict = "REFUSE: in the precompile range"
            print("%s %s: %s (W-5.1)" % (label, addr, verdict))
    return 0


def main(argv):
    def arg(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
    if argv == ["--selftest"]:
        return selftest()
    if argv in (["--write"], ["--check"]):
        stale = []
        for path, text in fixture_files().items():
            if not path.exists() or path.read_text() != text:
                stale.append(path)
                if argv == ["--write"]:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
        for path in stale:
            print(("wrote " if argv == ["--write"] else "stale: ") + str(path.relative_to(ROOT)))
        if not stale:
            print("flow fixtures are up to date")
        return 1 if stale and argv == ["--check"] else 0
    if "--rpc" in argv and arg("--rpc") and arg("--account"):
        return inspect(arg("--rpc"), arg("--account"), arg("--delegate"))
    print(__doc__.strip())
    return 0 if argv in (["--help"], ["-h"]) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
